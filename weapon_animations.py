"""
weapon_animations.py  ─  Bit Blaster 2 · Weapon Animation Showcase
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
Run:  python weapon_animations.py
Grid: all 47 weapons looping. Click → fullscreen. ← → navigate. ESC back. Q quit.
"""

import pygame, math, sys, random, os

# ─── Canvas ─────────────────────────────────────────────────────────────────
CW, CH      = 1280, 800
FPS         = 60
COLS        = 8
HEADER_H    = 52
CELL_W      = CW // COLS                        # 160
CELL_H      = (CH - HEADER_H) // 5             # ~149
PREV_H      = 76                                # animation preview height inside cell

# ─── Palette ────────────────────────────────────────────────────────────────
BG         = (5, 7, 13)
CELL_BG    = (10, 13, 22)
CELL_HOV   = (16, 22, 36)
BDIM       = (28, 34, 48)
BHOV       = (55, 75, 105)
TW         = (255, 255, 255)
TDIM       = (130, 145, 170)
TGHOST     = (55, 65, 85)

TYPE_CLR = {
    "ENERGY":    (0,   200, 255),
    "KINETIC":   (230, 225, 185),
    "EXPLOSIVE": (255, 115,  25),
    "ELEMENTAL": (55,  255, 125),
}

# ─── Weapon manifest ────────────────────────────────────────────────────────
WEAPONS = [
    ( 1,"Pulse Blaster",  "PULS","ENERGY",   (0,200,255),  "Standard"),
    ( 2,"Heavy Cannon",   "HVYC","EXPLOSIVE",(255,175,75), "Tank"),
    ( 3,"Twin Needles",   "TWND","KINETIC",  (195,255,140),"Ninja"),
    ( 4,"Soul Siphon",    "SOUL","ELEMENTAL",(185,45,105), "Vampire"),
    ( 5,"Fury Chain",     "FURY","KINETIC",  (255,95,25),  "Berserker"),
    ( 6,"Guardian Ray",   "GRDN","ENERGY",   (95,195,255), "Sentinel"),
    ( 7,"Phase Bolt",     "PHSB","ENERGY",   (155,135,255),"Wraith"),
    ( 8,"Command Pulse",  "CMND","ENERGY",   (255,215,95), "Drone Cmd"),
    ( 9,"Siege Mortar",   "SIGE","EXPLOSIVE",(195,195,215),"Titan"),
    (10,"Railgun",        "RAIL","KINETIC",  (195,215,255),None),
    (11,"Shotgun",        "SHOT","KINETIC",  (255,195,145),None),
    (12,"Tesla Coil",     "TESL","ENERGY",   (95,195,255), None),
    (13,"Phase Laser",    "PHLZ","ENERGY",   (0,255,255),  None),
    (14,"Missile Pod",    "MSSL","EXPLOSIVE",(255,115,25), None),
    (15,"Nuke",           "NUKE","EXPLOSIVE",(255,45,0),   None),
    (16,"Cryo-Caster",    "CRYO","ELEMENTAL",(95,215,255), None),
    (17,"Nanite Swarm",   "NANO","ELEMENTAL",(145,255,145),None),
    (18,"Acid Pool",      "ACID","ELEMENTAL",(95,255,45),  None),
    (19,"Flak Cannon",    "FLAK","EXPLOSIVE",(255,175,95), None),
    (20,"Plasma Caster",  "PLSM","ENERGY",   (75,215,255), None),
    (21,"Ricochet Disc",  "RICO","KINETIC",  (255,255,175),None),
    (22,"Ion Disruptor",  "IOND","ENERGY",   (145,175,255),None),
    (23,"Gravity Bomb",   "GRAV","EXPLOSIVE",(175,95,255), None),
    (24,"Void Fang",      "VOID","ENERGY",   (175,95,255), "Phantom"),
    (25,"Hellfire Lance", "HELL","EXPLOSIVE",(255,75,25),  "Harbinger"),
    (26,"Loot Blaster",   "LOOT","KINETIC",  (255,155,45), "Corsair"),
    (27,"Holy Lance",     "HOLY","ENERGY",   (215,175,255),"Valkyrie"),
    (28,"Venom Spike",    "VENM","ELEMENTAL",(175,255,45), "Scorpion"),
    (29,"Siege Breaker",  "BRKS","EXPLOSIVE",(95,155,195), "Colossus"),
    (30,"Glitch Shot",    "GLTC","ENERGY",   (145,195,255),"Specter"),
    (31,"Ram Driver",     "RAMD","KINETIC",  (255,195,45), "Juggernaut"),
    (32,"Plasma Cutter",  "PCUT","ENERGY",   (255,115,195),None),
    (33,"Ion Cannon",     "IONC","ENERGY",   (45,195,255), None),
    (34,"Cluster Bomb",   "CLST","EXPLOSIVE",(255,155,35), None),
    (35,"Napalm Launcher","NAPL","EXPLOSIVE",(255,75,15),  None),
    (36,"Frost Ray",      "FRST","ELEMENTAL",(145,215,255),None),
    (37,"Lightning Chain","LGHT","ELEMENTAL",(255,255,95), None),
    (38,"Gatling Turret", "GATL","KINETIC",  (215,195,145),None),
    (39,"Asteroid Drill", "DRLL","KINETIC",  (195,175,135),None),
    (40,"Solar Cannon",    "SOLC","ENERGY",   (255,200,60),  None),
    (41,"Quantum Shredder","QSHD","ENERGY",   (180,80,255),  None),
    (42,"Crystal Spike",   "CRSP","ELEMENTAL",(200,245,255), None),
    (43,"Meteor Strike",   "METR","EXPLOSIVE",(255,130,45),  None),
    (44,"Plasma Web",      "PLWB","ENERGY",   (100,255,200), None),
    (45,"Void Singularity","VSNG","ENERGY",   (120,40,200),  None),
    (46,"Magma Surge",     "MGMA","EXPLOSIVE",(255,80,20),   None),
    (47,"Arc Discharger",  "ARCD","ELEMENTAL",(255,240,80),  None),
]

# ═══════════════════════════════════════════════════════════════════════════════
#  CORE RENDERING PRIMITIVES
# ═══════════════════════════════════════════════════════════════════════════════

def lerp(a, b, t):    return a + (b - a) * t
def clamp(v, lo, hi): return max(lo, min(hi, v))
def frac(t, p):       return (t % p) / p
def eout(t):          return 1 - (1-t)**3
def eout2(t):         return 1 - (1-t)**2
def ein(t):           return t*t
def ein3(t):          return t*t*t
def esine(t):         return (1 - math.cos(t * math.pi)) * 0.5

def col_lerp(c1, c2, t):
    return (int(lerp(c1[0],c2[0],t)), int(lerp(c1[1],c2[1],t)), int(lerp(c1[2],c2[2],t)))

def col_bright(c, f):
    return (min(255,int(c[0]*f)), min(255,int(c[1]*f)), min(255,int(c[2]*f)))

def rng(seed):        return random.Random(seed)

# ─── Multi-pass radial glow ──────────────────────────────────────────────────
def radial_glow(surf, cx, cy, radius, color, peak_alpha=200, falloff=2.5):
    """Smooth radial glow blitted onto surf at (cx,cy)."""
    r = max(1, int(radius))
    s = pygame.Surface((r*2+2, r*2+2), pygame.SRCALPHA)
    for i in range(r, 0, -2):
        ratio = i / r
        a = int(peak_alpha * (ratio ** falloff))
        pygame.draw.circle(s, (*color, a), (r+1, r+1), i)
    surf.blit(s, (cx - r - 1, cy - r - 1))

# ─── High-quality beam ──────────────────────────────────────────────────────
def draw_beam(surf, x1, y1, x2, y2, color, core_w=2, glow_w=10, glow_a=60, core_a=255, flicker_t=0):
    """Multi-pass beam: outer glow → inner glow → bright core."""
    s = pygame.Surface(surf.get_size(), pygame.SRCALPHA)
    fa = int(glow_a * (0.85 + 0.15 * math.sin(flicker_t * 12)))
    for w, a in [(glow_w*2, fa//4), (glow_w, fa//2), (glow_w//2, fa), (core_w, core_a)]:
        if w < 1: w = 1
        pygame.draw.line(s, (*color, a), (x1,y1), (x2,y2), w)
    # bright white core
    pygame.draw.line(s, (255,255,255, int(core_a*0.6)), (x1,y1), (x2,y2), max(1, core_w//2))
    surf.blit(s, (0,0))

# ─── Fractal lightning ──────────────────────────────────────────────────────
def lightning_path(x1,y1,x2,y2, segs=10, jitter=10, seed=0):
    r = random.Random(seed)
    pts = [(float(x1),float(y1))]
    for i in range(1, segs):
        t2 = i/segs
        mx = lerp(x1,x2,t2) + r.uniform(-jitter,jitter)
        my = lerp(y1,y2,t2) + r.uniform(-jitter,jitter)
        pts.append((mx,my))
    pts.append((float(x2),float(y2)))
    return pts

def draw_lightning(surf, x1,y1,x2,y2, color, seed=0, segs=12, jitter=9, branches=2):
    pts = lightning_path(x1,y1,x2,y2,segs,jitter,seed)
    s = pygame.Surface(surf.get_size(), pygame.SRCALPHA)
    ipts = [(int(p[0]),int(p[1])) for p in pts]
    # outer glow
    if len(ipts) >= 2:
        pygame.draw.lines(s, (*color, 40), False, ipts, 7)
        pygame.draw.lines(s, (*color, 100), False, ipts, 3)
        pygame.draw.lines(s, (*color, 220), False, ipts, 1)
        pygame.draw.lines(s, (255,255,255,150), False, ipts, 1)
    # branches
    r2 = random.Random(seed+99)
    for _ in range(branches):
        bi = r2.randint(1, len(pts)-2)
        bx1,by1 = pts[bi]
        ang = r2.uniform(0, math.pi*2)
        blen = r2.uniform(8,20)
        bx2 = bx1 + math.cos(ang)*blen
        by2 = by1 + math.sin(ang)*blen
        bpts = lightning_path(bx1,by1,bx2,by2,4,4,seed+bi)
        ibpts = [(int(p[0]),int(p[1])) for p in bpts]
        if len(ibpts) >= 2:
            pygame.draw.lines(s, (*color, 150), False, ibpts, 1)
    surf.blit(s,(0,0))

# ─── Explosion ───────────────────────────────────────────────────────────────
def draw_explosion(surf, cx, cy, progress, max_r, color,
                   sparks=12, flash=True, smoke=True, seed=0):
    """Full multi-ring explosion. progress 0→1."""
    p = clamp(progress, 0, 1)
    r = random.Random(seed)

    # Initial fine debris burst
    if p < 0.18:
        burst_a = 1.0 - p / 0.18
        draw_impact_burst(surf, cx, cy, color, n=sparks*2,
                          max_dist=int(max_r*1.15), seed=seed+77, alpha=burst_a * 0.85)

    # Flash
    if flash and p < 0.25:
        fp = 1 - p/0.25
        radial_glow(surf, cx, cy, max_r*0.8, (255,255,220), int(180*fp), 1.2)
        # White-hot core gradient flash
        radial_glow2(surf, cx, cy, int(max_r*0.5*fp), (255,255,240),
                     col_bright(color, 1.5), int(220*fp), 1.0)

    # Fireballs (3 rings, gradient from white-hot core outward)
    colors = [col_bright(color,1.5), color, col_bright(color,0.55)]
    for ri, (rad_mult, ca) in enumerate([(1.0, 200), (0.75, 160), (0.5, 120)]):
        rad = int(max_r * rad_mult * eout(p))
        a   = int(ca * (1-p**1.5))
        if rad > 0:
            radial_glow(surf, cx, cy, rad, colors[ri], a, 1.8)
    # Gradient inner core (white → weapon color)
    core_r = int(max_r * 0.3 * eout(p))
    if core_r > 0 and p < 0.55:
        radial_glow2(surf, cx, cy, core_r, (255, 255, 240), color,
                     int(200*(1-p/0.55)), 1.1)

    # Shockwave ring (multi-ring volumetric burst)
    draw_ring_burst(surf, cx, cy, color, rings=3, max_r=int(max_r*1.5),
                    progress=p, alpha=int(200*(1-p*0.5)), seed=seed+3)

    # Sparks / debris
    for i in range(sparks):
        ang = r.uniform(0, math.pi*2)
        spd = r.uniform(0.4, 1.0)
        dist = max_r * 1.2 * spd * eout(p)
        sx = int(cx + math.cos(ang)*dist)
        sy = int(cy + math.sin(ang)*dist)
        sr = max(1, int(r.uniform(1,3) * (1-p)))
        sa = int(200*(1-p))
        sc = col_lerp(color, (255,255,200), r.random())
        ps = pygame.Surface((sr*2+2,sr*2+2), pygame.SRCALPHA)
        pygame.draw.circle(ps, (*sc,sa), (sr+1,sr+1), sr)
        surf.blit(ps, (sx-sr-1, sy-sr-1))

    # Smoke
    if smoke and p > 0.3:
        sp2 = (p-0.3)/0.7
        for i in range(6):
            sang = r.uniform(0, math.pi*2)
            sdist = max_r * 0.6 * sp2
            sx2 = int(cx + math.cos(sang)*sdist)
            sy2 = int(cy - sp2*18 + math.sin(sang)*sdist*0.3)
            sr2 = int(max_r * 0.5 * sp2)
            sa2 = int(60*(1-sp2))
            if sr2 > 0:
                sm = pygame.Surface((sr2*2+2,sr2*2+2), pygame.SRCALPHA)
                pygame.draw.circle(sm, (140,140,140,sa2), (sr2+1,sr2+1), sr2)
                surf.blit(sm, (sx2-sr2-1, sy2-sr2-1))

# ─── Projectile with trail ───────────────────────────────────────────────────
def draw_projectile(surf, x, y, color, r=5, trail_pts=None, trail_color=None):
    """Layered orb: glow → body → specular, optional trail."""
    if trail_pts:
        tc = trail_color or color
        for i, (tx, ty) in enumerate(trail_pts):
            fa = int(120 * (i/len(trail_pts))**0.5)
            fr = max(1, int(r * (i/len(trail_pts))))
            radial_glow(surf, tx, ty, fr+2, tc, fa, 2.0)
    radial_glow(surf, x, y, r*3, color, 80, 2.5)
    radial_glow(surf, x, y, r, color, 220, 1.0)
    s = pygame.Surface((r*2+2,r*2+2), pygame.SRCALPHA)
    pygame.draw.circle(s, (*color,240), (r+1,r+1), r)
    pygame.draw.circle(s, (255,255,255,200), (r-1,r-1), max(1,r//3))
    surf.blit(s, (x-r-1, y-r-1))


# ─── Fine impact burst ───────────────────────────────────────────────────────
def draw_impact_burst(surf, cx, cy, color, n=44, max_dist=26, seed=0, alpha=1.0):
    """Micro-debris: streaking 1-2 px shards radiating from an impact point."""
    r = random.Random(seed)
    sz = max_dist * 2 + 10
    s = pygame.Surface((sz, sz), pygame.SRCALPHA)
    oc = sz // 2
    for i in range(n):
        ang  = r.uniform(0, math.pi * 2)
        dist = r.uniform(1.5, max_dist)
        fade = 1.0 - dist / max_dist
        a    = int(min(255, 235 * fade * alpha))
        if a < 5: continue
        sx2 = oc + int(math.cos(ang) * dist * 0.68)
        sy2 = oc + int(math.sin(ang) * dist * 0.68)
        ex2 = oc + int(math.cos(ang) * dist)
        ey2 = oc + int(math.sin(ang) * dist)
        c2  = col_lerp(color, (255, 255, 220), r.uniform(0, 0.55))
        pygame.draw.line(s, (*c2, a), (sx2, sy2), (ex2, ey2), 1)
        pygame.draw.circle(s, (*c2, min(255, a + 45)), (ex2, ey2), 1)
    surf.blit(s, (cx - oc, cy - oc))

# ─── Gradient radial glow (inner→outer color) ────────────────────────────────
def radial_glow2(surf, cx, cy, radius, color_inner, color_outer,
                 peak_alpha=200, falloff=2.0):
    """Radial glow blending two colors: bright inner, faded outer."""
    r = max(1, int(radius))
    s = pygame.Surface((r*2+2, r*2+2), pygame.SRCALPHA)
    for i in range(r, 0, -2):
        ratio = i / r
        a = int(peak_alpha * (ratio ** falloff))
        c = col_lerp(color_inner, color_outer, 1.0 - ratio)
        pygame.draw.circle(s, (*c, a), (r+1, r+1), i)
    surf.blit(s, (cx - r - 1, cy - r - 1))

# ─── Kinetic spark shower ────────────────────────────────────────────────────
def draw_spark_shower(surf, cx, cy, color, n=18, max_len=16,
                      seed=0, alpha=1.0):
    """Short angular spark streaks — kinetic impact debris."""
    r = random.Random(seed)
    sz = max_len * 2 + 8
    s  = pygame.Surface((sz, sz), pygame.SRCALPHA)
    oc = sz // 2
    for i in range(n):
        ang    = r.uniform(0, math.pi * 2)
        length = r.uniform(2.5, max_len)
        tail   = length * r.uniform(0.25, 0.6)
        a      = int(r.uniform(130, 245) * alpha)
        c2     = col_lerp(color, (255, 255, 255), r.uniform(0, 0.6))
        ex2    = oc + int(math.cos(ang) * length)
        ey2    = oc + int(math.sin(ang) * length)
        tx2    = oc + int(math.cos(ang) * tail)
        ty2    = oc + int(math.sin(ang) * tail)
        pygame.draw.line(s, (*c2, a // 4), (oc, oc), (tx2, ty2), 1)
        pygame.draw.line(s, (*c2, a),       (tx2, ty2), (ex2, ey2), 1)
        pygame.draw.circle(s, (255, 248, 220, min(255, a + 50)), (ex2, ey2), 1)
    surf.blit(s, (cx - oc, cy - oc))

# ─── Volumetric ring burst (shockwave rings at different sizes) ───────────────
def draw_ring_burst(surf, cx, cy, color, rings=4, max_r=36, progress=0.0,
                    alpha=200, seed=0):
    """Multiple expanding rings at staggered radii – feels like concussive blast."""
    for ri in range(rings):
        phase = clamp(progress * 1.6 - ri * 0.2, 0, 1)
        if phase <= 0: continue
        rr  = int(max_r * eout(phase) * (0.5 + 0.5 * ri / rings))
        ra  = int(alpha * (1 - phase) * (1 - ri * 0.18))
        if rr < 2 or ra < 4: continue
        rs  = pygame.Surface((rr*2+6, rr*2+6), pygame.SRCALPHA)
        rc  = col_lerp(color, (255, 255, 255), 0.3 * (1 - ri/rings))
        pygame.draw.circle(rs, (*rc, ra),    (rr+3, rr+3), rr, 3)
        pygame.draw.circle(rs, (*color, ra//4), (rr+3, rr+3), rr+2, 1)
        surf.blit(rs, (cx - rr - 3, cy - rr - 3))

# ═══════════════════════════════════════════════════════════════════════════════
#  WEAPON ANIMATIONS — 39 unique, multi-pass, production quality
# ═══════════════════════════════════════════════════════════════════════════════

# ── 1. Pulse Blaster ─────────────────────────────────────────────────────────
def anim_pulse_blaster(surf, rect, t):
    C = (0, 200, 255)
    CW2 = (180, 240, 255)
    period = 0.45
    # Three staggered bolts
    for lane in range(3):
        f = frac(t + lane * period / 3, period)
        if f > 0.92: continue
        x = int(rect.x + f * rect.w)
        y = rect.centery + (lane - 1) * 11

        # Multi-layer energy trail
        trail_len = int(f * rect.w)
        ts = pygame.Surface((trail_len+2, 10), pygame.SRCALPHA)
        for tx in range(trail_len):
            tf = tx / max(1, trail_len)
            ta = int(160 * tf * (1 - f*0.4))
            tc2 = col_lerp(C, CW2, tf)
            ts.set_at((tx, 4), (*tc2, ta))
            if ta > 60:
                ts.set_at((tx, 3), (*tc2, ta//2))
                ts.set_at((tx, 5), (*tc2, ta//2))
        surf.blit(ts, (rect.x, y - 4))

        # Energy rings pulsing outward along the trail
        for ring in range(2):
            rf = frac(t * 3 + lane * 0.4 + ring * 0.5, 1.0)
            rx = int(rect.x + rf * x / rect.w * trail_len * 0.8) if trail_len > 0 else x
            rr = int(4 + 2*rf)
            ra = int(100*(1-rf))
            rs = pygame.Surface((rr*2+2,rr*2+2), pygame.SRCALPHA)
            pygame.draw.circle(rs, (*C, ra), (rr+1,rr+1), rr, 1)
            surf.blit(rs, (rect.x + int(rf * trail_len * 0.7) - rr - 1, y - rr - 1))

        # Bolt head: glow + core + specular
        radial_glow(surf, x, y, 10, C, 100, 2.0)
        bs = pygame.Surface((14,14), pygame.SRCALPHA)
        pygame.draw.circle(bs, (*C, 240), (7,7), 6)
        pygame.draw.ellipse(bs, (*CW2, 180), (3,3,4,4))
        pygame.draw.circle(bs, (255,255,255,200), (5,5), 2)
        surf.blit(bs, (x-7, y-7))

# ── 2. Heavy Cannon ──────────────────────────────────────────────────────────
def anim_heavy_cannon(surf, rect, t):
    C  = (255, 175, 75)
    period = 1.4
    f = frac(t, period)

    if f < 0.55:
        pf = eout(f / 0.55)
        x = int(rect.x + pf * rect.w)
        y = rect.centery

        # Smoke trail — rings left behind
        seg_count = max(1, int(pf * 20))
        for si in range(seg_count):
            sft = si / max(1, seg_count)
            sx = int(rect.x + sft * pf * rect.w)
            age = pf - sft * pf
            sr = int(6 + age * 12)
            sa = int(35 * (1-age*2) * (1-sft*0.5))
            if sa > 0 and sr > 0:
                sm = pygame.Surface((sr*2+2,sr*2+2), pygame.SRCALPHA)
                pygame.draw.circle(sm, (160,155,145,sa), (sr+1,sr+1), sr)
                surf.blit(sm, (sx-sr-1, y-sr-1))

        # Muzzle flash at left edge
        mf_a = int(200 * (1 - pf*2) if pf < 0.5 else 0)
        if mf_a > 0:
            radial_glow(surf, rect.x+4, y, 16, C, mf_a, 1.5)

        # Shell body — detailed: brass case + tip + rifling bands
        shell_w, shell_h = 30, 14
        ss = pygame.Surface((shell_w+8, shell_h+4), pygame.SRCALPHA)
        # Main body gradient
        for xi in range(shell_w):
            shade = int(255 * (0.6 + 0.4 * math.sin(xi/shell_w*math.pi)))
            gc = (min(255,int(C[0]*shade/255)), min(255,int(C[1]*shade/255)), 40)
            pygame.draw.line(ss, (*gc,240), (xi, 3), (xi, shell_h+1), 1)
        # Tip cap
        pygame.draw.polygon(ss, (255,220,180,240), [(shell_w,shell_h//2+2),(shell_w-8,3),(shell_w-8,shell_h+1)])
        pygame.draw.polygon(ss, (255,250,230,180), [(shell_w,shell_h//2+2),(shell_w-6,5),(shell_w-6,7)])
        # Rifling bands
        for band in range(3):
            bx = int(6 + band * (shell_w//3))
            pygame.draw.line(ss, (220,150,60,180), (bx,3),(bx,shell_h+1),2)
        # Rim
        pygame.draw.rect(ss, (180,130,50,200),(0,3,5,shell_h-1))
        surf.blit(ss, (x-shell_w//2, y-shell_h//2-2))
        radial_glow(surf, x, y, 14, C, 60, 2.5)

    else:
        ef = (f-0.55)/0.45
        ex = rect.right - 14
        ey = rect.centery
        # Fine kinetic debris at moment of impact
        if ef < 0.18:
            burst_f = 1.0 - ef / 0.18
            draw_impact_burst(surf, ex, ey, C,  n=55, max_dist=28, seed=42,   alpha=burst_f)
            draw_spark_shower(surf, ex, ey, (255,240,180), n=24, max_len=20, seed=43, alpha=burst_f)
            radial_glow2(surf, ex, ey, int(30*burst_f), (255,255,220), C, int(200*burst_f), 1.2)
        draw_explosion(surf, ex, ey, ef, 32, C, sparks=16, seed=42)

# ── 3. Twin Needles ──────────────────────────────────────────────────────────
def anim_twin_needles(surf, rect, t):
    C  = (195, 255, 140)
    CW2 = (255, 255, 220)
    period = 0.28

    for lane in range(2):
        f = frac(t + lane * period * 0.5, period)
        if f > 0.93: continue
        x = int(rect.x + f * rect.w)
        y = rect.centery + (lane*2-1) * 10

        # Hypersonic trail — tight bright streak with Mach diamonds
        trail_len = max(1, int(f * rect.w * 0.4))
        ts = pygame.Surface((trail_len+4, 6), pygame.SRCALPHA)
        for tx in range(trail_len):
            tf = tx / trail_len
            ta = int(220 * tf * (1-f*0.3))
            # Mach shock diamonds every ~12px
            is_diamond = (tx % 12 < 3)
            tc2 = (255,255,220,ta) if is_diamond else (*C, ta//2)
            ts.set_at((tx, 2), tc2)
            ts.set_at((tx, 3), tc2)
        surf.blit(ts, (x - trail_len, y - 2))

        # Conical shockwave ahead
        cone_len = int(18 * (1-f*0.3))
        for ci in range(cone_len):
            cf = ci / cone_len
            spread = int(cf * 5)
            ca = int(60 * (1-cf))
            cs2 = pygame.Surface((4, spread*2+2), pygame.SRCALPHA)
            cs2.fill((*CW2, ca))
            surf.blit(cs2, (x + ci, y - spread - 1))

        # Terminal micro-impact sparks at far end
        if f > 0.86:
            tip_a = (f - 0.86) / 0.07
            draw_spark_shower(surf, rect.right - 4, y, C,
                              n=int(14 * tip_a), max_len=12, seed=lane + int(t * 30), alpha=tip_a * 0.7)
            draw_impact_burst(surf, rect.right - 4, y, CW2,
                              n=int(20 * tip_a), max_dist=10, seed=lane + int(t * 30) + 5, alpha=tip_a * 0.5)

        # Needle tip: flat diamond shape
        ns = pygame.Surface((18, 8), pygame.SRCALPHA)
        pygame.draw.polygon(ns, (*C, 240), [(18,4),(10,1),(0,3),(0,5),(10,7)])
        pygame.draw.polygon(ns, (255,255,255,180), [(18,4),(12,2),(10,2)])
        surf.blit(ns, (x-9, y-4))
        radial_glow(surf, x+4, y, 8, C, 80, 2.5)

# ── 4. Soul Siphon ───────────────────────────────────────────────────────────
def anim_soul_siphon(surf, rect, t):
    C  = (185, 45, 105)
    C2 = (255, 60, 120)
    C3 = (255, 180, 220)

    # Core beam — undulating dark energy
    beam_s = pygame.Surface((rect.w, rect.h), pygame.SRCALPHA)
    mid = rect.h // 2
    for xi in range(rect.w):
        wave = math.sin(xi * 0.04 + t * 5) * 4 + math.sin(xi * 0.09 - t * 3) * 2
        cy2 = mid + int(wave)
        # Multi-layer beam cross-section
        for dy, (da, dc) in enumerate([(50,C),(100,C),(180,C2),(255,C3)]):
            dists = [6,4,2,0]
            d = dists[dy]
            if 0 <= cy2+d < rect.h:
                beam_s.set_at((xi, cy2+d), (*dc, da))
            if d > 0 and 0 <= cy2-d < rect.h:
                beam_s.set_at((xi, cy2-d), (*dc, da))
    surf.blit(beam_s, (rect.x, rect.y))

    # Life-drain orbs flowing FROM right TO left (reverse drain)
    for i in range(10):
        seed2 = int(t*25 + i*11) % 200
        r2 = rng(seed2 + i*7)
        f2 = frac(-t*0.6 + i*0.1, 1.0)  # right→left
        ox = int(rect.right - f2 * rect.w)
        oy = rect.centery + int(math.sin(t*3 + i*1.7) * 16)
        or2 = r2.randint(2,5)
        oa = int(180 * math.sin(f2 * math.pi))
        radial_glow(surf, ox, oy, or2+4, C2, oa, 2.0)
        os2 = pygame.Surface((or2*2+2,or2*2+2), pygame.SRCALPHA)
        pygame.draw.circle(os2, (*C3, oa), (or2+1,or2+1), or2)
        surf.blit(os2, (ox-or2-1, oy-or2-1))

    # Target enemy on right with drain vortex
    ex = rect.right - 14
    ey = rect.centery
    radial_glow(surf, ex, ey, 14, C, 80, 1.5)
    es = pygame.Surface((24,24), pygame.SRCALPHA)
    pygame.draw.circle(es, (80,20,40,180),(12,12),10)
    pygame.draw.circle(es, (*C,100),(12,12),10,2)
    surf.blit(es, (ex-12, ey-12))
    # Drain swirl
    for si in range(8):
        sang = math.pi*2*si/8 + t*4
        sdist = int(8 + 4*math.sin(t*3+si))
        sx = ex + int(math.cos(sang)*sdist)
        sy = ey + int(math.sin(sang)*sdist)
        ss2 = pygame.Surface((5,5),pygame.SRCALPHA)
        pygame.draw.circle(ss2, (*C2, 160), (2,2), 2)
        surf.blit(ss2, (sx-2, sy-2))

# ── 5. Fury Chain ────────────────────────────────────────────────────────────
def anim_fury_chain(surf, rect, t):
    C  = (255, 95, 25)
    C2 = (255, 200, 80)

    # Fire rate escalates over cycle: slow start → rapid fire frenzy
    cycle_period = 2.0
    cycle_f = frac(t, cycle_period)
    fire_rate = lerp(0.35, 0.08, cycle_f)  # interval between shots

    # Draw rage meter at bottom
    meter_w = int(rect.w * cycle_f)
    ms = pygame.Surface((meter_w, 4), pygame.SRCALPHA)
    for mx in range(meter_w):
        mf = mx / max(1, meter_w)
        mc = col_lerp((255,100,30),(255,50,0),mf)
        ms.set_at((mx, 0), (*mc, 200))
        ms.set_at((mx, 1), (*mc, 200))
        ms.set_at((mx, 2), (*mc, 120))
        ms.set_at((mx, 3), (*mc, 60))
    surf.blit(ms, (rect.x, rect.bottom - 8))

    # Shots
    for shot_i in range(20):
        offset = shot_i * fire_rate
        f2 = frac(t + offset, fire_rate * 22)
        if f2 > 0.9: continue
        sx = int(rect.x + f2 * rect.w)
        sy = rect.centery + int(math.sin(shot_i * 2.3 + t * 2) * 10)

        # Fury bolt — elongated teardrop with heat shimmer
        size = int(lerp(6, 10, cycle_f))
        trail = int(lerp(10, 22, cycle_f))
        # Trail
        for tx in range(trail):
            tf = tx / trail
            ta = int(180 * tf * (1-f2*0.4))
            tc2 = col_lerp(C2, C, tf)
            ts2 = pygame.Surface((4,4), pygame.SRCALPHA)
            pygame.draw.circle(ts2, (*tc2, ta), (2,2), 2)
            surf.blit(ts2, (sx - trail + tx - 2, sy - 2))
        # Core
        radial_glow(surf, sx, sy, size, C, 120, 2.0)
        bs = pygame.Surface((size*2+2,size*2+2), pygame.SRCALPHA)
        pygame.draw.circle(bs, (*C,240),(size+1,size+1),size)
        pygame.draw.circle(bs, (*C2,200),(size,size),size//2)
        pygame.draw.circle(bs, (255,255,255,180),(size-1,size-1),max(1,size//4))
        surf.blit(bs, (sx-size-1, sy-size-1))

    # Chain links between shots (energy arcs)
    prev_x, prev_y = None, None
    drawn = 0
    for shot_i in range(5):
        f3 = frac(t + shot_i*0.12, 0.6)
        if f3 > 0.85: continue
        cx2 = int(rect.x + f3 * rect.w)
        cy3 = rect.centery + int(math.sin(shot_i*2.3 + t*2) * 10)
        if prev_x and drawn < 3:
            s2 = pygame.Surface((rect.w, rect.h), pygame.SRCALPHA)
            pygame.draw.line(s2, (*C, 40), (prev_x-rect.x, prev_y-rect.y), (cx2-rect.x,cy3-rect.y), 3)
            surf.blit(s2, (rect.x, rect.y))
        prev_x, prev_y = cx2, cy3
        drawn += 1

# ── 6. Guardian Ray ──────────────────────────────────────────────────────────
def anim_guardian_ray(surf, rect, t):
    C  = (95, 195, 255)
    C2 = (200, 240, 255)

    # Sustained focused beam — tightens over time
    pulse_a = 160 + int(80 * math.sin(t * 7))

    # Draw beam with multiple layers
    draw_beam(surf,
              rect.x, rect.centery,
              rect.right, rect.centery,
              C, core_w=3, glow_w=14, glow_a=50, core_a=pulse_a, flicker_t=t)

    # Energy nodes / focusing lenses along beam
    for ni in range(4):
        nf = ni / 3
        nx = int(rect.x + nf * rect.w)
        ny = rect.centery
        node_pulse = frac(t*1.5 + ni*0.25, 1.0)
        nr = int(4 + 3 * (1-node_pulse))
        na = int(150 * (1-node_pulse))
        ns = pygame.Surface((nr*2+4,nr*2+4), pygame.SRCALPHA)
        pygame.draw.circle(ns, (*C, na), (nr+2,nr+2), nr, 2)
        pygame.draw.circle(ns, (*C2, na//2), (nr+2,nr+2), nr+2, 1)
        surf.blit(ns, (nx-nr-2, ny-nr-2))

    # Impact on right: shield-penetrating burst
    ex = rect.right - 8
    ey = rect.centery
    burst_a = int(100 + 80 * math.sin(t*9))
    radial_glow(surf, ex, ey, 18, C, burst_a, 1.8)
    # Shield crack effect
    for crack in range(5):
        ca = math.radians(crack*36 + t*20)
        cl = int(10 + 5*math.sin(t*4+crack))
        cs2 = pygame.Surface((rect.w, rect.h), pygame.SRCALPHA)
        pygame.draw.line(cs2, (*C2, 140),
                         (ex-rect.x, ey-rect.y),
                         (ex-rect.x+int(math.cos(ca)*cl), ey-rect.y+int(math.sin(ca)*cl)), 1)
        surf.blit(cs2, (rect.x, rect.y))

# ── 7. Phase Bolt ────────────────────────────────────────────────────────────
def anim_phase_bolt(surf, rect, t):
    C  = (155, 135, 255)
    C2 = (220, 200, 255)
    C3 = (80, 60, 180)

    period = 1.0
    f = frac(t, period)
    x = int(rect.x + f * rect.w)
    y = rect.centery

    # Dimensional membrane tears behind the bolt
    for tear in range(3):
        tx2 = x - 20 - tear*15
        t_age = tear/3
        for ty_off in range(-8, 9, 2):
            ta = int(80*(1-t_age))
            if ta < 5: continue
            dm = pygame.Surface((4,4), pygame.SRCALPHA)
            # Chromatic split
            dm.set_at((0,0), (C3[0],20,C3[2],ta))
            dm.set_at((2,2), (C[0],C[1],255,ta))
            surf.blit(dm, (tx2, y+ty_off))

    # Phase flicker — bolt is semi-transparent, appears/disappears
    phase_vis = (math.sin(t * 14) > -0.3)
    if phase_vis:
        # Ghost afterimages at -4 offsets
        for offset, alpha in [(-16, 40), (-8, 90), (0, 255)]:
            px = x + offset
            opacity = alpha * (0.7 + 0.3*math.sin(t*18+offset))
            radial_glow(surf, px, y, 12, C, int(80*alpha/255), 2.5)
            bs = pygame.Surface((20,20), pygame.SRCALPHA)
            # Star/cross shape
            pygame.draw.polygon(bs, (*C, int(opacity)),
                [(10,0),(12,8),(20,10),(12,12),(10,20),(8,12),(0,10),(8,8)])
            surf.blit(bs, (px-10, y-10))

    # Dimensional rift at impact point
    if f > 0.7:
        rip_f = (f-0.7)/0.3
        ex = rect.right - 8
        ey = rect.centery
        for i in range(8):
            ra = math.radians(i*45 + t*30)
            rl = int(16 * rip_f)
            rx = ex + int(math.cos(ra)*rl)
            ry = ey + int(math.sin(ra)*rl*0.6)
            rs2 = pygame.Surface((rect.w,rect.h), pygame.SRCALPHA)
            pygame.draw.line(rs2, (*C2, int(180*(1-rip_f))),
                             (ex-rect.x,ey-rect.y), (rx-rect.x,ry-rect.y), 1)
            surf.blit(rs2, (rect.x,rect.y))

# ── 8. Command Pulse ─────────────────────────────────────────────────────────
def anim_command_pulse(surf, rect, t):
    C  = (255, 215, 95)
    C2 = (255, 255, 200)

    # Target dummy on right with targeting reticle
    tx3 = rect.right - 16
    ty3 = rect.centery
    # Reticle spinning
    rot = t * 45
    for ri in range(4):
        ra = math.radians(ri*90 + rot)
        r1x = int(tx3 + math.cos(ra) * 12)
        r1y = int(ty3 + math.sin(ra) * 12)
        r2x2 = int(tx3 + math.cos(ra) * 8)
        r2y2 = int(ty3 + math.sin(ra) * 8)
        rs = pygame.Surface((rect.w, rect.h), pygame.SRCALPHA)
        pygame.draw.line(rs, (*C,180), (r1x-rect.x,r1y-rect.y),(r2x2-rect.x,r2y2-rect.y),2)
        surf.blit(rs, (rect.x,rect.y))
    # Crosshair
    cs3 = pygame.Surface((rect.w,rect.h), pygame.SRCALPHA)
    pygame.draw.line(cs3, (*C,100),(tx3-8-rect.x,ty3-rect.y),(tx3-4-rect.x,ty3-rect.y),1)
    pygame.draw.line(cs3, (*C,100),(tx3+4-rect.x,ty3-rect.y),(tx3+8-rect.x,ty3-rect.y),1)
    pygame.draw.line(cs3, (*C,100),(tx3-rect.x,ty3-8-rect.y),(tx3-rect.x,ty3-4-rect.y),1)
    pygame.draw.line(cs3, (*C,100),(tx3-rect.x,ty3+4-rect.y),(tx3-rect.x,ty3+8-rect.y),1)
    surf.blit(cs3, (rect.x,rect.y))
    radial_glow(surf, tx3, ty3, 10, C, 60, 2.0)

    # 3 AI-guided seekers with homing paths
    for i in range(3):
        f = frac(t * 0.85 + i * 0.27, 0.85)
        if f > 0.95: continue
        # Start Y spread, home to target Y
        start_y = rect.centery + (i-1)*22
        sx2 = int(rect.x + f * rect.w)
        sy2 = int(lerp(start_y, ty3, ein(f)))
        # Sine wobble during flight
        wobble = math.sin(f * math.pi * 3 + i*1.5) * (1-f) * 8
        sy2 += int(wobble)

        # Exhaust plume behind
        for ex2 in range(8):
            ef2 = ex2/8
            epx = sx2 - int(ef2*20)
            epy = sy2 + int(math.sin(t*8+i+ex2)*3)
            ea = int(120*(1-ef2))
            eps = pygame.Surface((5,5), pygame.SRCALPHA)
            ec = col_lerp(C, (255,120,20), ef2)
            pygame.draw.circle(eps, (*ec,ea),(2,2),2)
            surf.blit(eps, (epx-2, epy-2))

        # Seeker body (arrowhead + body)
        seeker_s = pygame.Surface((20, 10), pygame.SRCALPHA)
        pygame.draw.polygon(seeker_s, (*C,230),[(20,5),(13,1),(2,3),(2,7),(13,9)])
        pygame.draw.polygon(seeker_s, (*C2,180),[(20,5),(15,2),(15,3)])
        # Fins
        pygame.draw.polygon(seeker_s, (*C,160),[(6,3),(2,0),(2,3)])
        pygame.draw.polygon(seeker_s, (*C,160),[(6,7),(2,10),(2,7)])
        surf.blit(seeker_s, (sx2-10, sy2-5))
        radial_glow(surf, sx2+6, sy2, 6, C, 80, 2.5)

# ── 9. Siege Mortar ──────────────────────────────────────────────────────────
def anim_siege_mortar(surf, rect, t):
    C  = (195, 195, 215)
    C2 = (255, 255, 200)
    period = 2.2

    f = frac(t, period)
    arc_height = 40

    if f < 0.52:
        pf = f / 0.52
        x = int(rect.x + pf * rect.w)
        # Parabolic arc
        y = int(rect.centery - arc_height * math.sin(pf * math.pi))

        # Smoke trail along arc
        trail_pts = []
        for ti in range(int(pf * 30)):
            tpf = ti / 30
            tpx = int(rect.x + tpf * rect.w)
            tpy = int(rect.centery - arc_height * math.sin(tpf * math.pi))
            trail_pts.append((tpx, tpy))
        for ti, (tpx, tpy) in enumerate(trail_pts[::2]):
            tf = ti / max(1, len(trail_pts)//2)
            sr = int(3 + tf * 7)
            sa = int(30*(1-tf))
            sm = pygame.Surface((sr*2+2,sr*2+2), pygame.SRCALPHA)
            pygame.draw.circle(sm,(150,145,140,sa),(sr+1,sr+1),sr)
            surf.blit(sm,(tpx-sr-1,tpy-sr-1))

        # Shell — large, heavy, detailed
        # Rotation angle based on arc tangent
        angle = math.atan2(-(arc_height * math.pi * math.cos(pf*math.pi)), rect.w)
        shell_s = pygame.Surface((36, 20), pygame.SRCALPHA)
        # Body
        pygame.draw.ellipse(shell_s, (*C,240),(0,4,36,12))
        pygame.draw.ellipse(shell_s, (*C2,200),(20,5,14,10))
        # Tip
        pygame.draw.polygon(shell_s, (*C2,230),[(36,10),(27,4),(27,16)])
        pygame.draw.polygon(shell_s, (255,255,255,180),[(36,10),(30,5),(28,6)])
        # Bands
        for b in [8,16,24]:
            pygame.draw.line(shell_s, (160,160,180,200),(b,4),(b,16),2)
        surf.blit(shell_s, (x-18, y-10))
        radial_glow(surf, x, y, 14, C, 60, 2.5)

    else:
        ef = (f - 0.52) / 0.48
        ex = rect.right - 18
        ey = rect.centery
        if ef < 0.18:
            burst_f = 1.0 - ef / 0.18
            draw_impact_burst(surf, ex, ey, C,  n=65, max_dist=34, seed=7,  alpha=burst_f)
            draw_spark_shower(surf, ex, ey, C2, n=28, max_len=24, seed=8,  alpha=burst_f)
            radial_glow2(surf, ex, ey, int(36 * burst_f), (255, 255, 230), C,
                         int(220 * burst_f), 1.1)
        if ef < 0.18:
            burst_f = 1.0 - ef / 0.18
            draw_impact_burst(surf, ex, ey, C,  n=65, max_dist=34, seed=7,  alpha=burst_f)
            draw_spark_shower(surf, ex, ey, C2, n=28, max_len=24, seed=8,   alpha=burst_f)
            radial_glow2(surf, ex, ey, int(36 * burst_f), (255, 255, 230), C, int(220 * burst_f), 1.1)
        draw_explosion(surf, ex, ey, ef, 38, C, sparks=20, seed=7)
        # Ground shockwave
        gsr = int(55 * eout(ef))
        gsa = int(180*(1-ef))
        if gsr > 0:
            gs2 = pygame.Surface((gsr*2+4,14), pygame.SRCALPHA)
            pygame.draw.ellipse(gs2, (*C,gsa//2),(0,2,gsr*2,10))
            pygame.draw.ellipse(gs2, (*C,gsa),(0,4,gsr*2,6),2)
            surf.blit(gs2, (ex-gsr-2, ey+10))

# ── 10. Railgun ──────────────────────────────────────────────────────────────
def anim_railgun(surf, rect, t):
    # Matches in-game: fast piercing slug with tracer line, bright white/blue core
    C   = (200, 220, 255)
    C2  = (100, 160, 255)
    C3  = (50,  80,  180)
    CW  = (255, 255, 255)
    period = 1.2

    f  = frac(t, period)
    mx = rect.x + 16
    my = rect.centery

    if f < 0.12:
        # ── MUZZLE CHARGE — brief barrel glow ──
        cf = eout(f / 0.12)
        # Small muzzle glow building
        radial_glow(surf, mx, my, int(8 + 10 * cf), C2, int(140 * cf), 1.0)
        radial_glow(surf, mx, my, int(4 + 4 * cf), CW, int(200 * cf), 0.8)

    elif f < 0.55:
        # ── SLUG IN FLIGHT — fast tracer crossing the cell ──
        ff = (f - 0.12) / 0.43
        ff_e = eout(ff)

        # Slug position — moves left to right across cell
        slug_x = int(lerp(mx, rect.right - 6, ff_e))
        slug_y = my

        # Tracer line behind slug (fading tail)
        _trail_len = min(slug_x - mx, int(rect.w * 0.45))
        _trail_start = max(mx, slug_x - _trail_len)
        # Outer dim trail
        pygame.draw.line(surf, C3, (int(_trail_start), slug_y), (slug_x, slug_y), 4)
        # Mid trail
        pygame.draw.line(surf, C2, (int(_trail_start + _trail_len * 0.3), slug_y), (slug_x, slug_y), 3)
        # Bright core trail
        pygame.draw.line(surf, C, (int(_trail_start + _trail_len * 0.6), slug_y), (slug_x, slug_y), 1)

        # Slug head — bright dot with glow (matches in-game rendering)
        radial_glow(surf, slug_x, slug_y, 12, C3, 120, 1.2)
        _ss = pygame.Surface((10, 10), pygame.SRCALPHA)
        pygame.draw.circle(_ss, (*CW, 240), (5, 5), 4)
        pygame.draw.circle(_ss, (*C, 200), (5, 5), 2)
        surf.blit(_ss, (slug_x - 5, slug_y - 5))

        # Muzzle flash fading out
        if ff < 0.3:
            _mf = 1.0 - ff / 0.3
            radial_glow(surf, mx, my, int(14 * _mf), CW, int(180 * _mf), 0.9)

    elif f < 0.70:
        # ── IMPACT — slug hits right edge ──
        _if = (f - 0.55) / 0.15
        _if_e = eout(_if)
        _ix = rect.right - 6
        _iy = my

        # Fading tracer line across full path
        _ta = int(180 * (1 - _if_e))
        if _ta > 4:
            _ts = pygame.Surface((rect.w, 6), pygame.SRCALPHA)
            pygame.draw.line(_ts, (*C3, _ta // 3), (0, 3), (rect.w, 3), 4)
            pygame.draw.line(_ts, (*C2, _ta // 2), (int(rect.w * 0.3), 3), (rect.w, 3), 2)
            surf.blit(_ts, (rect.x, my - 3))

        # Impact flash
        _fr = int(lerp(18, 3, _if_e))
        radial_glow(surf, _ix, _iy, _fr, C2, int(200 * (1 - _if_e)), 1.0)
        radial_glow(surf, _ix, _iy, _fr // 2, CW, int(240 * (1 - _if_e)), 0.7)

        # Small spark burst
        if _if < 0.4:
            draw_impact_burst(surf, _ix, _iy, CW, n=16, max_dist=22, seed=10, alpha=1.0 - _if / 0.4)
            draw_spark_shower(surf, _ix, _iy, C, n=8, max_len=18, seed=12, alpha=1.0 - _if / 0.4)

    # else: idle gap before next shot


# ── 11. Shotgun ──────────────────────────────────────────────────────────────
def anim_shotgun(surf, rect, t):
    C  = (255, 195, 145)
    C2 = (255, 240, 200)
    period = 1.0

    f = frac(t, period)
    spread_angles = [-22, -14, -7, 0, 7, 14, 22]

    if f < 0.08:
        # Muzzle flash
        mf = f / 0.08
        radial_glow(surf, rect.x+8, rect.centery, int(28*(1-mf)), (255,220,150), int(220*(1-mf)), 1.3)
        # Blast shockwave cone
        for ang in spread_angles:
            ra = math.radians(ang)
            cone_len = int(30*(1-mf))
            cs3 = pygame.Surface((rect.w,rect.h),pygame.SRCALPHA)
            pygame.draw.line(cs3, (255,220,150,int(150*(1-mf))),
                             (8, rect.h//2),
                             (8+int(math.cos(ra)*cone_len), rect.h//2+int(math.sin(ra)*cone_len)),2)
            surf.blit(cs3,(rect.x,rect.y))

        # Ejected brass casing
        bc_f = f/0.08
        bcy = rect.centery - int(bc_f * 12)
        bcx = rect.x + 15
        bcs = pygame.Surface((10,5),pygame.SRCALPHA)
        pygame.draw.ellipse(bcs,(200,160,60,200),(0,1,10,3))
        surf.blit(bcs,(bcx,bcy))

    elif f < 0.6:
        pf = (f-0.08)/0.52
        for i, ang in enumerate(spread_angles):
            ra = math.radians(ang)
            dist = eout(pf) * rect.w * 0.82
            px = int(rect.x + 8 + math.cos(ra)*dist)
            py = int(rect.centery + math.sin(ra)*dist)

            # Per-pellet trail
            trail_len = int(pf * 20)
            for tr in range(trail_len):
                tf = tr/trail_len
                trx = int(px - math.cos(ra)*(trail_len-tr)*2)
                try2 = int(py - math.sin(ra)*(trail_len-tr)*2)
                ta = int(80*(1-tf)*(1-pf*0.5))
                ts = pygame.Surface((5,5),pygame.SRCALPHA)
                pygame.draw.circle(ts,(*C,ta),(2,2),2)
                surf.blit(ts,(trx-2,try2-2))

            # Terminal kinetic sparks when pellets are near range edge
            if pf > 0.72:
                spark_a = (pf - 0.72) / 0.28
                draw_spark_shower(surf, px, py, C2, n=8, max_len=8,
                                  seed=i * 100 + int(t * 25), alpha=spark_a * 0.65)

            # Pellet
            pr2 = 4
            pa = int(220*(1-pf*0.3))
            radial_glow(surf, px, py, pr2+4, C, int(80*(1-pf)), 2.5)
            ps = pygame.Surface((pr2*2+2,pr2*2+2),pygame.SRCALPHA)
            pygame.draw.circle(ps,(*C,pa),(pr2+1,pr2+1),pr2)
            pygame.draw.circle(ps,(255,255,255,150),(pr2-1,pr2-1),max(1,pr2//3))
            surf.blit(ps,(px-pr2-1,py-pr2-1))

# ── 12. Tesla Coil ───────────────────────────────────────────────────────────
def anim_tesla_coil(surf, rect, t):
    C  = (95, 195, 255)
    C2 = (200, 240, 255)

    # 3 enemies arranged in cluster
    enemies = [
        (rect.x + 28, rect.centery - 16),
        (rect.x + 65, rect.centery + 14),
        (rect.right - 28, rect.centery - 8),
    ]

    # Draw enemies with health/shield indicators
    for ei, (ex2, ey2) in enumerate(enemies):
        # Shield bubble
        sb_r = 12
        sa2 = int(80 + 40 * math.sin(t*3+ei*1.5))
        sbs = pygame.Surface((sb_r*2+4,sb_r*2+4),pygame.SRCALPHA)
        pygame.draw.circle(sbs, (*C,sa2), (sb_r+2,sb_r+2), sb_r, 2)
        surf.blit(sbs,(ex2-sb_r-2,ey2-sb_r-2))
        # Body
        es2 = pygame.Surface((20,20),pygame.SRCALPHA)
        pygame.draw.polygon(es2, (80,80,110,200), [(10,0),(20,10),(10,20),(0,10)])
        surf.blit(es2,(ex2-10,ey2-10))

    # Chain lightning between enemies (different seed per frame = animation)
    seed = int(t * 18)
    for i in range(len(enemies)-1):
        ex1,ey1 = enemies[i]
        ex2,ey2 = enemies[i+1]
        draw_lightning(surf,ex1,ey1,ex2,ey2,C,seed=seed+i*3,segs=14,jitter=10,branches=3)

        # Corona sparks at junction
        for sp in range(8):
            sr2 = rng(seed*7+sp+i*11)
            sang = sr2.uniform(0,math.pi*2)
            sdist = sr2.uniform(4,16)
            sx = int(lerp(ex1,ex2,0.5)+math.cos(sang)*sdist)
            sy = int(lerp(ey1,ey2,0.5)+math.sin(sang)*sdist)
            sa3 = sr2.randint(80,200)
            ss2 = pygame.Surface((4,4),pygame.SRCALPHA)
            pygame.draw.circle(ss2,(*C2,sa3),(2,2),1)
            surf.blit(ss2,(sx-2,sy-2))

    # Source coil on left
    coil_x, coil_y = rect.x+8, rect.centery
    radial_glow(surf,coil_x,coil_y,12,C,int(120+60*math.sin(t*6)),1.5)
    cs4 = pygame.Surface((14,14),pygame.SRCALPHA)
    pygame.draw.circle(cs4,(*C,240),(7,7),6)
    pygame.draw.circle(cs4,(255,255,255,200),(5,5),2)
    surf.blit(cs4,(coil_x-7,coil_y-7))
    # Draw lightning from source to first enemy
    draw_lightning(surf,coil_x,coil_y,enemies[0][0],enemies[0][1],C,seed=seed+99,segs=8,jitter=6)

# ── 13. Phase Laser ──────────────────────────────────────────────────────────
def anim_phase_laser(surf, rect, t):
    C  = (0, 255, 255)
    C2 = (180, 255, 255)

    # Continuous beam — pixel-by-pixel with heat shimmer & undulation
    s = pygame.Surface((rect.w, rect.h), pygame.SRCALPHA)
    mid = rect.h//2
    for xi in range(rect.w):
        # Double sine undulation
        wave = (math.sin(xi*0.05 + t*9) * 3 +
                math.sin(xi*0.11 - t*5) * 1.5)
        cy2 = mid + int(wave)

        # Heat shimmer: multi-layer beam cross-section
        beam_layers = [
            (12, 20,  C),
            (8,  50,  C),
            (4,  120, C),
            (2,  200, C),
            (1,  255, C2),
        ]
        for thickness, peak_a, dc in beam_layers:
            for dy in range(-thickness, thickness+1):
                ypos = cy2 + dy
                if 0 <= ypos < rect.h:
                    dist = abs(dy)/thickness if thickness > 0 else 0
                    alpha = int(peak_a * (1 - dist**1.5))
                    if alpha > 0:
                        existing = s.get_at((xi, ypos))
                        new_a = min(255, existing[3] + alpha)
                        s.set_at((xi, ypos), (*dc, new_a))

    surf.blit(s, (rect.x, rect.y))

    # Muzzle point glow (left)
    mgl = int(140+60*math.sin(t*11))
    radial_glow(surf, rect.x, rect.centery, 16, C, mgl, 1.4)

    # Cutting point (right) — target melting with gradient bloom
    cx2 = rect.right - 6
    cy2 = rect.centery
    glow_pulse = int(120+80*math.sin(t*9))
    radial_glow2(surf, cx2, cy2, 28, (255,255,200), C, glow_pulse, 1.4)
    radial_glow(surf,  cx2, cy2, 14, C, glow_pulse, 1.6)
    # Micro-molten burst at laser contact
    draw_impact_burst(surf, cx2, cy2, (255, 220, 80), n=18, max_dist=12,
                      seed=int(t*12), alpha=0.55)
    # Molten splash particles
    for si in range(6):
        sr2 = rng(int(t*15)+si)
        sang = sr2.uniform(math.pi*0.3, math.pi*0.7)
        sdist = sr2.uniform(4,18)
        spx = int(cx2+math.cos(sang)*sdist)
        spy = int(cy2+math.sin(sang)*sdist)
        sps = pygame.Surface((5,5),pygame.SRCALPHA)
        sc2 = (255, int(sr2.uniform(180,255)), 80)
        pygame.draw.circle(sps,(*sc2,int(sr2.uniform(100,200))),(2,2),2)
        surf.blit(sps,(spx-2,spy-2))

# ── 14. Missile Pod ──────────────────────────────────────────────────────────
def anim_missile_pod(surf, rect, t):
    C  = (255, 115, 25)
    C2 = (255, 200, 80)
    C3 = (200, 120, 60)

    for mi in range(3):
        f = frac(t*0.75 + mi*0.28, 1.0)
        if f > 0.97: continue

        launch_y = rect.centery + (mi-1)*18
        # S-curve homing path toward center
        sx2 = int(rect.x + f * rect.w)
        sy2 = int(lerp(launch_y, rect.centery, ein(f)))
        wobble = math.sin(f*math.pi*2 + mi*2.1) * (1-f) * 6
        sy2 += int(wobble)

        # Exhaust plume — fading smoke + fire
        for ex2 in range(12):
            ef2 = ex2/12
            epx = sx2 - int(ef2*28)
            epy = sy2 + int(math.sin(t*7+mi+ex2*0.5)*3)
            # Fire core (near)
            if ef2 < 0.3:
                fr = int(4*(1-ef2/0.3))
                fa = int(200*(1-ef2/0.3))
                ec = col_lerp(C2, C, ef2/0.3)
                eps = pygame.Surface((fr*2+2,fr*2+2),pygame.SRCALPHA)
                pygame.draw.circle(eps,(*ec,fa),(fr+1,fr+1),fr)
                surf.blit(eps,(epx-fr-1,epy-fr-1))
            # Smoke (far)
            else:
                sr3 = int(3+(ef2-0.3)*8)
                sa3 = int(40*(1-ef2))
                sm = pygame.Surface((sr3*2+2,sr3*2+2),pygame.SRCALPHA)
                pygame.draw.circle(sm,(150,145,140,sa3),(sr3+1,sr3+1),sr3)
                surf.blit(sm,(epx-sr3-1,epy-sr3-1))

        # Missile body — detailed with nose, fins, markings
        ms = pygame.Surface((26,10),pygame.SRCALPHA)
        # Body
        pygame.draw.rect(ms,(*C3,230),(0,3,22,4))
        pygame.draw.rect(ms,(*C,200),(0,3,14,4))
        # Nose cone
        pygame.draw.polygon(ms,(*C2,240),[(26,5),(18,2),(18,8)])
        pygame.draw.polygon(ms,(255,255,255,160),[(26,5),(22,3),(20,4)])
        # Fins
        pygame.draw.polygon(ms,(*C,200),[(6,3),(2,0),(0,3)])
        pygame.draw.polygon(ms,(*C,200),[(6,7),(2,10),(0,7)])
        # Warning stripe
        pygame.draw.rect(ms,(255,255,50,180),(14,3,2,4))
        surf.blit(ms,(sx2-13,sy2-5))
        radial_glow(surf,sx2+10,sy2,6,C2,80,2.5)

        # Proximity explosion at end
        if f > 0.85:
            ef3 = (f-0.85)/0.15
            if ef3 < 0.22:
                bf3 = 1.0 - ef3 / 0.22
                draw_impact_burst(surf, sx2+14, sy2, C,  n=38, max_dist=18, seed=mi*10+1, alpha=bf3)
                draw_spark_shower(surf, sx2+14, sy2, C2, n=16, max_len=14, seed=mi*10+2, alpha=bf3)
            draw_explosion(surf,sx2+14,sy2,ef3,18,C,sparks=8,flash=True,smoke=False,seed=mi*10)

# ── 15. Nuke ─────────────────────────────────────────────────────────────────
def anim_nuke(surf, rect, t):
    C   = (255, 45,  0)
    C2  = (255, 180, 40)
    C3  = (255, 255, 200)
    C4  = (255, 100, 20)
    CSM = (70,  60,  55)    # smoke
    CRED = (255, 0, 0)
    period = 4.0

    f  = frac(t, period)
    ex = rect.x + int(rect.w * 0.76)
    ey = rect.centery

    if f < 0.34:
        # ── WARHEAD FLIGHT ───────────────────────────────────────────────────
        pf = eout(f / 0.34)
        x  = int(rect.x + pf * rect.w * 0.76)
        y  = rect.centery

        # Two overlapping DEFCON warning rings — pulsing fast
        for wring in range(2):
            warn_f = frac(t * (4+wring) + wring*0.5, 1.0)
            warn_r = int(10 + warn_f * 32)
            warn_a = int(180 * (1 - warn_f) * pf)
            if warn_a < 6: continue
            ws2 = pygame.Surface((warn_r*2+4, warn_r*2+4), pygame.SRCALPHA)
            pygame.draw.circle(ws2, (*CRED, warn_a),   (warn_r+2,warn_r+2), warn_r, 3)
            pygame.draw.circle(ws2, (255,80,0, warn_a//2),(warn_r+2,warn_r+2), warn_r+4, 1)
            surf.blit(ws2, (x-warn_r-2, y-warn_r-2))

        # Rocket exhaust — 28 trail steps, wide smoke plume
        for tr in range(28):
            tf  = tr / 28
            tx2 = x - int(tf * 56)
            ty2 = y + int(math.sin(tf * math.pi * 5 + t * 7) * 7)
            # Fire core near warhead
            if tf < 0.22:
                fr2 = (1 - tf / 0.22)
                fc2 = col_lerp(C3, C4, tf / 0.22)
                fr3 = int(fr2 * 14 + 2)
                fps = pygame.Surface((fr3*2+2, fr3*2+2), pygame.SRCALPHA)
                pygame.draw.circle(fps, (*fc2, int(240*fr2)), (fr3+1,fr3+1), fr3)
                surf.blit(fps, (tx2-fr3-1, ty2-fr3-1))
            # Billowing smoke — widens over distance
            tr3 = int(3 + tf * 18)
            ta  = int(65 * (1-tf*tf) * pf)
            sm  = pygame.Surface((tr3*2+2, tr3*2+2), pygame.SRCALPHA)
            sc3 = col_lerp((200,185,175), (45,40,35), tf)
            pygame.draw.circle(sm, (*sc3, ta), (tr3+1,tr3+1), tr3)
            surf.blit(sm, (tx2-tr3-1, ty2-tr3-1))
        # Exhaust sparks
        for si in range(12):
            sr_ = rng(int(t*16)+si*7)
            pygame.draw.circle(surf, (*C2, int(sr_.uniform(80,200)*pf)),
                (x - sr_.randint(2,22), y + sr_.randint(-10,10)), 2)

        # Warhead body — detailed military casing
        ws3 = pygame.Surface((56, 28), pygame.SRCALPHA)
        pygame.draw.ellipse(ws3, (55, 55, 65, 248), (0, 6, 50, 16))
        pygame.draw.ellipse(ws3, (80, 80, 92, 210), (2, 7, 32, 14))
        # Sheen highlight
        pygame.draw.ellipse(ws3, (110,110,125,100), (4, 7, 24, 5))
        # Nosecone
        pygame.draw.polygon(ws3, (*C, 248), [(56,14),(42,5),(42,23)])
        pygame.draw.polygon(ws3, (255,220,100,230), [(56,14),(49,7),(47,8)])
        # Nuclear warning bands
        for band_x in [10, 19, 29]:
            pygame.draw.line(ws3, (*C, 230), (band_x, 6), (band_x, 22), 3)
            pygame.draw.line(ws3, (*C3, 130), (band_x, 7), (band_x, 13), 1)
        # Arming indicator — rapid blink
        blink = abs(math.sin(t * 12))
        pygame.draw.circle(ws3, (255, 15, 15, 245), (8, 14), 6)
        pygame.draw.circle(ws3, (255, 100, 50, int(200*blink)), (7, 13), 3)
        pygame.draw.circle(ws3, (255, 255, 180, int(180*blink)), (8, 14), 6, 1)
        # Fins
        pygame.draw.polygon(ws3, (45,45,58,210), [(5,6),(0,0),(0,6)])
        pygame.draw.polygon(ws3, (45,45,58,210), [(5,22),(0,28),(0,22)])
        surf.blit(ws3, (x-32, y-14))
        radial_glow2(surf, x+20, y, 18, C2, C, 110, 2.0)

    elif f < 0.42:
        # ── AIRBURST CRITICALITY ─────────────────────────────────────────────
        ef0  = (f - 0.34) / 0.08
        ef0e = eout(ef0)

        # Background scorches white — the whole sky bleaches
        scorch_a = int(ef0e * 200)
        scorch_s = pygame.Surface((rect.w, rect.h), pygame.SRCALPHA)
        for row in range(rect.h):
            d = abs(row - rect.h//2) / (rect.h//2)
            scorch_s.fill((*C3, int(scorch_a * (1-d**2))), (0, row, rect.w, 1))
        surf.blit(scorch_s, (rect.x, rect.y))

        # 8 EMP rings racing outward at different speeds
        for ri in range(8):
            rph   = clamp(ef0 * 3.5 - ri * 0.3, 0, 1)
            if rph <= 0: continue
            emp_r = int((ri + 1) * 10 * eout(rph))
            emp_a = int(220 * (1-rph) * (1-ri*0.08))
            if emp_r < 2 or emp_a < 4: continue
            es2   = pygame.Surface((emp_r*2+6, emp_r*2+6), pygame.SRCALPHA)
            emp_c = col_lerp(C3, C2, ri/7)
            w_    = max(1, 5 - ri//2)
            pygame.draw.circle(es2, (*emp_c, emp_a),    (emp_r+3,emp_r+3), emp_r, w_)
            pygame.draw.circle(es2, (255,255,255,emp_a//2),(emp_r+3,emp_r+3), emp_r+2, 1)
            surf.blit(es2, (ex-emp_r-3, ey-emp_r-3))

        # White-hot critical mass at center
        radial_glow2(surf, ex, ey, int(48*ef0e), C3, C,  int(255*ef0e), 0.6)
        radial_glow2(surf, ex, ey, int(28*ef0e), C3, C3, int(255*ef0e), 0.4)
        radial_glow( surf, ex, ey, int(14*ef0e), (255,255,255), int(255*ef0e), 0.3)

    else:
        # ── NUCLEAR DETONATION ───────────────────────────────────────────────
        ef  = (f - 0.42) / 0.58

        # Background: sky turns dark orange-red as mushroom cloud rises
        sky_c = col_lerp((255,180,60), (30,20,10), ef * 0.7)
        sky_a = int(ef * 120)
        sky_s = pygame.Surface((rect.w, rect.h), pygame.SRCALPHA)
        sky_s.fill((*sky_c, sky_a))
        surf.blit(sky_s, (rect.x, rect.y))

        # PHASE 1: FIREBALL — multi-shell growing sphere (0→0.4)
        fire_p = clamp(ef / 0.40, 0, 1)
        for layer, (rs, lc, la, lfall) in enumerate([
            (1.00, (255,255,255), 240, 1.0),
            (0.88, (255,255,210), 220, 1.1),
            (0.72, (255,230,100), 200, 1.2),
            (0.58, C2,            185, 1.3),
            (0.44, C4,            165, 1.5),
            (0.30, C,             145, 1.7),
            (0.18, (180,30,0),    120, 2.0),
        ]):
            fr3 = int(rect.w * 0.52 * rs * eout(fire_p))
            fa2 = int(la * (1 - fire_p**lfall))
            if fr3 > 0 and fa2 > 4:
                radial_glow(surf, ex, ey, fr3, lc, fa2, 1.3 + layer*0.12)

        # PHASE 2: DEBRIS AVALANCHE (0→0.28)
        if ef < 0.28:
            bf = 1.0 - ef / 0.28
            draw_impact_burst(surf, ex, ey, C,   n=120, max_dist=60, seed=15, alpha=bf)
            draw_impact_burst(surf, ex, ey, C3,  n=80,  max_dist=46, seed=16, alpha=bf*0.85)
            draw_impact_burst(surf, ex, ey, C2,  n=55,  max_dist=30, seed=17, alpha=bf*0.65)
            draw_impact_burst(surf, ex, ey, CSM, n=35,  max_dist=18, seed=20, alpha=bf*0.45)
            draw_spark_shower(surf, ex, ey, C3,  n=60,  max_len=54,  seed=18, alpha=bf)
            draw_spark_shower(surf, ex, ey, C2,  n=35,  max_len=36,  seed=19, alpha=bf*0.7)

        draw_explosion(surf, ex, ey, ef, 48, C, sparks=32, seed=15)

        # PHASE 3: CONCENTRIC SHOCKWAVES — 7 rings, enormous radius
        draw_ring_burst(surf, ex, ey, C,  rings=7, max_r=rect.w//2,
                        progress=ef, alpha=int(220*(1-ef*0.55)), seed=15)
        draw_ring_burst(surf, ex, ey, C3, rings=5, max_r=int(rect.w*0.4),
                        progress=clamp(ef*1.3, 0, 1), alpha=int(180*(1-ef*0.6)), seed=21)

        # Ground overpressure — tri-layer flattened ellipse
        gsr = int(rect.w * 0.46 * eout(ef))
        gsa = int(240 * (1 - ef**0.8))
        if gsr > 3:
            gs2 = pygame.Surface((gsr*2+8, 30), pygame.SRCALPHA)
            for gi, (gw, gth, ga_) in enumerate([
                (gsr*2,    12, gsa//5),
                (gsr*2-10,  8, gsa//2),
                (gsr*2-20,  5, gsa),
            ]):
                if gw > 4:
                    pygame.draw.ellipse(gs2, (*col_lerp(C,C3,gi/2), ga_),
                                        (0, 8+gi*3, gw, gth-gi), 2)
            surf.blit(gs2, (ex-gsr-4, ey+10))

        # PHASE 4: MUSHROOM CLOUD (ef>0.18)
        if ef > 0.18:
            stem_f = clamp((ef - 0.18) / 0.82, 0, 1)
            stem_h = int(rect.h * 0.72 * eout(stem_f))
            stem_w = int(4 + 8 * math.sin(stem_f * math.pi * 0.6))

            # Stem — pixel-perfect turbulent column
            stem_s = pygame.Surface((stem_w*5+6, stem_h+4), pygame.SRCALPHA)
            for sy2 in range(stem_h):
                sf2  = sy2 / max(stem_h,1)
                # Rayleigh-Taylor billows — alternating wide/narrow
                sw2  = stem_w + int(4 * math.sin(sf2 * math.pi * 8 + t * 4))
                sw2  = max(1, sw2)
                # 3 color layers: outer smoke, mid hot, inner lava
                for sw_off, sw_col, sw_a in [
                    (sw2+4, col_lerp(CSM,(50,45,40),sf2), int(90*(1-sf2*0.6)*(1-stem_f*0.5))),
                    (sw2,   col_lerp((220,140,60),(80,70,65),sf2), int(130*(1-sf2*0.7)*(1-stem_f*0.45))),
                ]:
                    if sw_off > 0:
                        pygame.draw.line(stem_s, (*sw_col, sw_a),
                            (stem_w*2-sw_off+3, sy2), (stem_w*2+sw_off+3, sy2), 1)
                # Lava core at base
                if sf2 < 0.30:
                    lava_a = int(200 * (1-sf2/0.30) * (1-stem_f*0.55))
                    lava_c = col_lerp(C3, C2, sf2/0.30)
                    pygame.draw.line(stem_s, (*lava_c, lava_a),
                        (stem_w*2-3+3, sy2), (stem_w*2+3+3, sy2), 1)
            surf.blit(stem_s, (ex-stem_w*2-3, ey-stem_h-2))

            # Stem fire particles rising
            if stem_f < 0.6:
                for spi in range(8):
                    spr = rng(int(t*8)+spi*11)
                    spx = ex + spr.randint(-stem_w, stem_w)
                    spy = ey - int(spr.random() * stem_h)
                    spa = int(spr.uniform(60,150)*(1-stem_f/0.6))
                    sps = pygame.Surface((6,6),pygame.SRCALPHA)
                    pygame.draw.circle(sps, (*col_lerp(C4,C2,spr.random()), spa),(3,3),3)
                    surf.blit(sps, (spx-3, spy-3))

            # Cap cloud — massive toroidal mushroom head
            cap_r = int(lerp(8, rect.w * 0.36, eout(stem_f)))
            cap_y = ey - stem_h
            # 5-layer cap: outer dark → inner bright
            for cap_l, (cap_rs, cap_lc, cap_la) in enumerate([
                (1.00, (45,40,35),    int(110*(1-stem_f*0.55))),
                (0.82, (90,75,60),    int(130*(1-stem_f*0.5))),
                (0.64, (170,120,55),  int(140*(1-stem_f*0.48))),
                (0.46, (220,140,60),  int(150*(1-stem_f*0.45))),
                (0.28, C2,            int(160*(1-stem_f*0.5))),
            ]):
                cr3 = int(cap_r * cap_rs)
                if cr3 > 1 and cap_la > 4:
                    radial_glow(surf, ex, cap_y, cr3, cap_lc, cap_la, 1.2 + cap_l*0.15)
            # Toroidal detail ring
            if cap_r > 12:
                for ta4 in range(0, 360, 6):
                    ta5  = math.radians(ta4)
                    tx4  = ex + int(math.cos(ta5) * cap_r * 0.82)
                    ty4  = cap_y + int(math.sin(ta5) * cap_r * 0.36)
                    tc4  = col_lerp((60,52,42),(190,138,58), abs(math.sin(ta5)))
                    ta6  = int(90 * (1-stem_f*0.5))
                    ts4  = pygame.Surface((5,5),pygame.SRCALPHA)
                    pygame.draw.circle(ts4, (*tc4, ta6),(2,2),2)
                    surf.blit(ts4, (tx4-2, ty4-2))

        # PHASE 5: RADIOACTIVE FALLOUT raining up then drifting
        if ef > 0.28:
            fall_f = (ef - 0.28) / 0.72
            for fi3 in range(22):
                fr4  = rng(int(t*5)+fi3*11)
                fx4  = ex + fr4.randint(-rect.w//2+4, rect.w//2-4)
                fy4  = ey - int(fall_f * rect.h * 0.85 * fr4.random()) - 8
                fa4  = int(fr4.uniform(50,130)*(1-fall_f))
                if fa4 < 6: continue
                fc4  = fr4.choice([C, C2, (210,210,90),(130,210,70),(255,180,0)])
                fs4  = pygame.Surface((5,5),pygame.SRCALPHA)
                pygame.draw.circle(fs4, (*fc4, fa4),(2,2),2)
                surf.blit(fs4, (fx4-2, fy4-2))


# ── 16. Cryo-Caster ──────────────────────────────────────────────────────────
def anim_cryo_caster(surf, rect, t):
    C  = (95, 215, 255)
    C2 = (200, 240, 255)
    C3 = (230, 248, 255)
    period = 1.3

    f = frac(t, period)

    if f < 0.5:
        pf = eout(f/0.5)
        x = int(rect.x + pf * rect.w)
        y = rect.centery

        # Ice crystal projectile (hexagonal)
        # Frozen vapor trail
        for tr in range(8):
            tf = tr/8
            tx2 = x - int(tf*22)
            tr2 = int(3+tf*5)
            ta = int(80*(1-tf))
            ts = pygame.Surface((tr2*2+2,tr2*2+2),pygame.SRCALPHA)
            pygame.draw.circle(ts,(*C,ta),(tr2+1,tr2+1),tr2)
            surf.blit(ts,(tx2-tr2-1,y-tr2-1))
            # Ice shard fragments in trail
            if tf > 0.3:
                sa4 = rng(int(t*10)+tr)
                for _ in range(2):
                    fx = tx2 + sa4.randint(-6,6)
                    fy = y + sa4.randint(-6,6)
                    fs = pygame.Surface((4,4),pygame.SRCALPHA)
                    pygame.draw.polygon(fs,(*C2,int(60*(1-tf))),[(2,0),(4,2),(2,4),(0,2)])
                    surf.blit(fs,(fx-2,fy-2))

        # Crystal projectile: layered hexagon
        radial_glow(surf,x,y,14,C,100,2.2)
        cs2 = pygame.Surface((22,22),pygame.SRCALPHA)
        # Hex shape
        hex_pts = [(11+int(9*math.cos(math.radians(i*60+t*60))),
                    11+int(9*math.sin(math.radians(i*60+t*60)))) for i in range(6)]
        pygame.draw.polygon(cs2,(*C,200),hex_pts)
        # Inner hex
        hex_pts2 = [(11+int(5*math.cos(math.radians(i*60-t*60))),
                     11+int(5*math.sin(math.radians(i*60-t*60)))) for i in range(6)]
        pygame.draw.polygon(cs2,(*C2,180),hex_pts2)
        pygame.draw.polygon(cs2,(255,255,255,160),[(11,11-2),(14,14),(11,11+2),(8,8)])
        surf.blit(cs2,(x-11,y-11))

    else:
        # FREEZE — ice crystallizes from impact point
        ff = (f-0.5)/0.5
        ex = rect.right - 14
        ey = rect.centery

        # Freeze radial spread
        for arm in range(12):
            ang = math.radians(arm*30)
            arm_len = int(28 * eout(ff))
            arm_s = pygame.Surface((rect.w,rect.h),pygame.SRCALPHA)
            ax1 = ex - rect.x
            ay1 = ey - rect.y
            ax2 = ax1 + int(math.cos(ang)*arm_len)
            ay2 = ay1 + int(math.sin(ang)*arm_len)
            a4 = int(200*(1-ff))
            pygame.draw.line(arm_s,(*C,a4),(ax1,ay1),(ax2,ay2),2)
            # Ice facets at tips
            pygame.draw.line(arm_s,(*C2,a4//2),(ax2,ay2),
                             (ax2+int(math.cos(ang+0.4)*5),ay2+int(math.sin(ang+0.4)*5)),1)
            pygame.draw.line(arm_s,(*C2,a4//2),(ax2,ay2),
                             (ax2+int(math.cos(ang-0.4)*5),ay2+int(math.sin(ang-0.4)*5)),1)
            surf.blit(arm_s,(rect.x,rect.y))

        # Ice impact burst — fine crystal shards scatter on freeze
        if ff < 0.22:
            draw_impact_burst(surf, ex, ey, C2, n=38, max_dist=18, seed=16, alpha=(1-ff/0.22))
            draw_spark_shower(surf, ex, ey, C3, n=16, max_len=14, seed=17, alpha=(1-ff/0.22)*0.7)
        # Ice crystal formation at center
        radial_glow2(surf, ex, ey, int(22*ff), (255,255,255), C3, int(160*(1-ff)), 1.3)
        radial_glow(surf,  ex, ey, int(14*ff), C3, int(150*(1-ff)), 1.4)

# ── 17. Nanite Swarm ─────────────────────────────────────────────────────────
def anim_nanite_swarm(surf, rect, t):
    C  = (145, 255, 145)
    C2 = (80, 200, 80)
    C3 = (220, 255, 220)
    period = 2.5

    f = frac(t, period)
    # Cloud grows as kills accumulate
    cloud_r = int(10 + f * 26)
    cx2 = int(rect.x + f * rect.w * 0.75)
    cy2 = rect.centery

    # Self-replicating particle physics — each particle orbits, spawns
    n_particles = int(8 + f * 28)
    for i in range(n_particles):
        seed2 = i * 17
        sr2 = rng(seed2)
        # Orbit parameters
        orbit_r = cloud_r * (0.3 + 0.7 * sr2.random())
        orbit_speed = sr2.uniform(1.5, 4) * (1 if sr2.random() > 0.5 else -1)
        orbit_phase = sr2.uniform(0, math.pi*2)
        orbit_tilt = sr2.uniform(0.4, 1.0)  # eccentricity

        ang = orbit_phase + t * orbit_speed
        px = cx2 + int(math.cos(ang) * orbit_r)
        py = cy2 + int(math.sin(ang) * orbit_r * orbit_tilt)

        # Nanite — tiny bright dot with micro-trail
        pa = int(160 + 80*math.sin(ang*2 + t*3))
        pr2 = sr2.randint(1, 3)
        ps2 = pygame.Surface((pr2*2+2,pr2*2+2),pygame.SRCALPHA)
        pygame.draw.circle(ps2,(*C,pa),(pr2+1,pr2+1),pr2)
        pygame.draw.circle(ps2,(255,255,255,int(pa*0.6)),(pr2,pr2),max(1,pr2//2))
        surf.blit(ps2,(px-pr2-1,py-pr2-1))

        # Micro-trail (2 steps back)
        for step in range(3):
            sa4 = math.pi/30 * step
            tpx = cx2 + int(math.cos(ang-sa4)*orbit_r)
            tpy = cy2 + int(math.sin(ang-sa4)*orbit_r*orbit_tilt)
            ta = int(pa//3 * (1-step/3))
            ts2 = pygame.Surface((3,3),pygame.SRCALPHA)
            pygame.draw.circle(ts2,(*C2,ta),(1,1),1)
            surf.blit(ts2,(tpx-1,tpy-1))

    # Central glow — grows with swarm
    radial_glow(surf,cx2,cy2,cloud_r,C,int(60+40*f),2.0)

    # "Eating" sparks at the leading edge
    for ki in range(4):
        ka = math.radians(ki*90 + t*120)
        kx = cx2 + int(math.cos(ka)*(cloud_r+4))
        ky = cy2 + int(math.sin(ka)*(cloud_r+4))
        ks = pygame.Surface((5,5),pygame.SRCALPHA)
        pygame.draw.circle(ks,(*C3,200),(2,2),2)
        surf.blit(ks,(kx-2,ky-2))

# ── 18. Acid Pool ────────────────────────────────────────────────────────────
def anim_acid_pool(surf, rect, t):
    C  = (95, 255, 45)
    C2 = (180, 255, 80)
    C3 = (40, 120, 20)
    period = 1.8

    f = frac(t, period)

    if f < 0.32:
        pf = f/0.32
        x = int(rect.x + pf * rect.w * 0.62)
        # Arc down
        y = int(rect.centery - 12*math.sin(pf*math.pi))

        # Dripping blob with surface tension wobble
        wobble_t = t * 8
        blob_s = pygame.Surface((22,22),pygame.SRCALPHA)
        for bi in range(16):
            ba = math.radians(bi*22.5)
            br = 7 + 2*math.sin(wobble_t+bi*0.7)
            bx2 = int(11+br*math.cos(ba))
            by2 = int(11+br*math.sin(ba))
            pygame.draw.line(blob_s,(*C,240),(11,11),(bx2,by2),1)
        pygame.draw.circle(blob_s,(*C,220),(11,11),7)
        pygame.draw.circle(blob_s,(*C2,180),(9,9),3)
        pygame.draw.circle(blob_s,(255,255,255,160),(8,8),1)
        surf.blit(blob_s,(x-11,y-11))
        radial_glow(surf,x,y,12,C,80,2.5)

    else:
        # Spreading acid pool with bubbling
        pf2 = (f-0.32)/0.68
        cx3 = int(rect.x + rect.w*0.62)
        cy3 = rect.centery + 10

        pw2 = int(48*eout(pf2))
        ph = int(16*eout(pf2))
        if pw2 < 2: pw2 = 2
        if ph < 1: ph = 1

        # Pool — layered ellipses with animated color
        pool_s = pygame.Surface((pw2*2+4,ph*2+4),pygame.SRCALPHA)
        for pi2 in range(4):
            pf3 = 1 - pi2/4
            ppa = int((120-pi2*20)*eout(pf2))
            pc = col_lerp(C3,C,pf3)
            pygame.draw.ellipse(pool_s,(*pc,ppa),
                                (pi2*2,ph//2+pi2,pw2*2-pi2*4,ph-pi2*2))
        surf.blit(pool_s,(cx3-pw2-2,cy3-ph//2-2))

        # Corrosion glow
        radial_glow(surf,cx3,cy3,pw2*0.6,C,int(60*eout(pf2)),2.0)

        # Steam rising
        for st in range(5):
            sr2 = rng(int(t*8)+st)
            sx2 = cx3+sr2.randint(-pw2+4,pw2-4)
            sy2 = cy3-ph-int(pf2*20*sr2.random())-6
            ssr = sr2.randint(3,7)
            ssa = int(50*sr2.random())
            sm2 = pygame.Surface((ssr*2+2,ssr*2+2),pygame.SRCALPHA)
            pygame.draw.circle(sm2,(200,255,180,ssa),(ssr+1,ssr+1),ssr)
            surf.blit(sm2,(sx2-ssr-1,sy2-ssr-1))

        # Bubbles
        for bi2 in range(8):
            br2 = rng(int(t*5+bi2*3))
            bx2 = cx3+br2.randint(-pw2+3,pw2-3)
            by2 = cy3+br2.randint(-ph//2+1,ph//2-1)
            bsz = br2.randint(1,3)
            ba2 = int(180*br2.random())
            bs2 = pygame.Surface((bsz*2+4,bsz*2+4),pygame.SRCALPHA)
            pygame.draw.circle(bs2,(*C,ba2),(bsz+2,bsz+2),bsz,1)
            surf.blit(bs2,(bx2-bsz-2,by2-bsz-2))

# ── 19. Flak Cannon ──────────────────────────────────────────────────────────
def anim_flak_cannon(surf, rect, t):
    C  = (255, 175, 95)
    C2 = (255, 240, 200)
    period = 0.55

    for burst in range(3):
        f = frac(t*1.8 + burst*0.13, 1.0)
        if f > 0.75: continue
        x = int(rect.x + eout(f/0.65)*rect.w if f < 0.65 else rect.right)
        y = rect.centery + (burst-1)*8

        # Shell flight
        if f < 0.65:
            # Brass shell with spin
            spin = t*8 + burst*1.5
            ss2 = pygame.Surface((18,10),pygame.SRCALPHA)
            pygame.draw.ellipse(ss2,(*C,230),(0,2,18,6))
            # Highlight from spin
            hi_x = int(9+6*math.cos(spin))
            pygame.draw.ellipse(ss2,(*C2,150),(hi_x-2,3,5,4))
            surf.blit(ss2,(x-9,y-5))
            radial_glow(surf,x+4,y,6,C,60,2.5)

            # Trail
            for tr in range(5):
                tfrac = tr/5
                trx = x - int(tfrac*14)
                ta = int(100*(1-tfrac))
                ts2 = pygame.Surface((7,7),pygame.SRCALPHA)
                pygame.draw.circle(ts2,(*C,ta),(3,3),3)
                surf.blit(ts2,(trx-3,y-3))

        # Airburst explosion with fine fragmentation
        if f > 0.6:
            ef = (f-0.6)/0.4
            ix = x if f < 0.65 else rect.right-8
            if ef < 0.22:
                bf = 1.0 - ef / 0.22
                draw_impact_burst(surf, ix, y, C,  n=32, max_dist=16, seed=burst*7+10, alpha=bf)
                draw_spark_shower(surf, ix, y, C2, n=14, max_len=12, seed=burst*7+11, alpha=bf)
            draw_explosion(surf, ix, y, ef, 16, C, sparks=10, smoke=False, seed=burst*7)

    # Ejected brass casings
    for bc in range(2):
        bcf = frac(t*2.5+bc*0.4, 1.0)
        if bcf > 0.5:
            bx2 = int(rect.x + 14 + bcf*10)
            by2 = int(rect.centery - 8 - bcf*12 + bcf*bcf*20)
            ba2 = math.degrees(bcf*math.pi*3)
            bcs = pygame.Surface((10,5),pygame.SRCALPHA)
            pygame.draw.ellipse(bcs,(200,160,60,int(220*(1-bcf*2) if bcf < 0.5 else 0)),
                                (0,1,10,3))
            surf.blit(bcs,(bx2,by2))

# ── 20. Plasma Caster ────────────────────────────────────────────────────────
def anim_plasma_caster(surf, rect, t):
    C  = (75, 215, 255)
    C2 = (200, 240, 255)
    C3 = (20, 120, 180)
    period = 1.4

    f = frac(t, period)
    # Bouncing plasma sphere — 3 bounces with energy transfer
    # Position
    if f < 0.32:
        bf = f/0.32
        x = int(rect.x + bf*rect.w*0.33)
        y = int(rect.centery - 24*math.sin(bf*math.pi))
    elif f < 0.63:
        bf = (f-0.32)/0.31
        x = int(rect.x + rect.w*0.33 + bf*rect.w*0.34)
        y = int(rect.centery + 18*math.sin(bf*math.pi))
    else:
        bf = (f-0.63)/0.37
        x = int(rect.x + rect.w*0.67 + bf*rect.w*0.33)
        y = int(rect.centery - 12*math.sin(bf*math.pi))

    # Magnetic field lines around sphere
    for fi2 in range(8):
        fa2 = math.radians(fi2*45 + t*90)
        field_r = 14+4*math.sin(t*3+fi2)
        fx2 = x + int(math.cos(fa2)*field_r)
        fy2 = y + int(math.sin(fa2)*field_r*0.6)
        fs = pygame.Surface((5,5),pygame.SRCALPHA)
        pygame.draw.circle(fs,(*C3,100),(2,2),2)
        surf.blit(fs,(fx2-2,fy2-2))

    # Sphere: glow → outer → inner → core → specular
    radial_glow(surf,x,y,22,C,70,2.5)
    radial_glow(surf,x,y,14,C,140,1.8)
    s = pygame.Surface((22,22),pygame.SRCALPHA)
    pygame.draw.circle(s,(*C,240),(11,11),10)
    pygame.draw.circle(s,(*C2,180),(11,11),7)
    pygame.draw.circle(s,(255,255,255,220),(8,8),3)
    pygame.draw.circle(s,(*C3,160),(11,11),5)
    surf.blit(s,(x-11,y-11))

    # Bounce sparks at inflection points
    bounce_xs = [int(rect.x+rect.w*0.33), int(rect.x+rect.w*0.67)]
    for bx2 in bounce_xs:
        bphase = frac(t*0.72, 1.0)
        if abs(x-bx2) < 15:
            for si2 in range(8):
                sa2 = math.pi*2*si2/8+t*4
                sdist = int(10*bphase)
                sx2 = bx2+int(math.cos(sa2)*sdist)
                sy2 = rect.centery+int(math.sin(sa2)*sdist)
                ss2 = pygame.Surface((5,5),pygame.SRCALPHA)
                pygame.draw.circle(ss2,(*C2,int(180*(1-bphase))),(2,2),2)
                surf.blit(ss2,(sx2-2,sy2-2))

# ── 21. Ricochet Disc ────────────────────────────────────────────────────────
def anim_ricochet_disc(surf, rect, t):
    C  = (255, 255, 175)
    C2 = (255, 230, 80)
    C3 = (180, 160, 40)
    period = 1.2

    f = frac(t, period)
    # Bounce path: down-right then up-right
    if f < 0.5:
        bf = f/0.5
        x = int(rect.x + bf*rect.w*0.52)
        y = int(rect.centery + 20*math.sin(bf*math.pi))
    else:
        bf = (f-0.5)/0.5
        x = int(rect.x + rect.w*0.52 + bf*rect.w*0.48)
        y = int(rect.centery - 16*math.sin(bf*math.pi))

    spin = t * 10
    disc_r = 9

    # Motion blur trail — ghost discs at past positions
    for ghost in range(4):
        gf = f - ghost*0.04
        if gf < 0: continue
        if gf < 0.5:
            gx = int(rect.x + (gf/0.5)*rect.w*0.52)
            gy = int(rect.centery + 20*math.sin((gf/0.5)*math.pi))
        else:
            gbf = (gf-0.5)/0.5
            gx = int(rect.x + rect.w*0.52 + gbf*rect.w*0.48)
            gy = int(rect.centery - 16*math.sin(gbf*math.pi))
        ga = int(40*(1-ghost/4))
        gs2 = pygame.Surface((disc_r*2+2,disc_r*2+2),pygame.SRCALPHA)
        pygame.draw.circle(gs2,(*C,ga),(disc_r+1,disc_r+1),disc_r)
        surf.blit(gs2,(gx-disc_r-1,gy-disc_r-1))

    # Cutting sparks in path
    for si in range(6):
        sf = frac(t*3+si*0.16, 1.0)
        sx = int(rect.x + sf*rect.w)
        sy = rect.centery + int(6*math.sin(t*4+si))
        ss = pygame.Surface((5,5),pygame.SRCALPHA)
        pygame.draw.circle(ss,(*C2,int(100*(1-sf))),(2,2),1)
        surf.blit(ss,(sx-2,sy-2))

    # Disc: spinning blades with razor edges
    radial_glow(surf,x,y,disc_r+6,C,80,2.5)
    ds = pygame.Surface((disc_r*2+4,disc_r*2+4),pygame.SRCALPHA)
    # Blade slots
    for blade in range(8):
        ba = math.radians(blade*45+spin*57.3)
        bx2 = int(disc_r+2+disc_r*math.cos(ba))
        by2 = int(disc_r+2+disc_r*math.sin(ba))
        pygame.draw.line(ds,(*C3,200),(disc_r+2,disc_r+2),(bx2,by2),2)
    # Outer ring
    pygame.draw.circle(ds,(*C,230),(disc_r+2,disc_r+2),disc_r,2)
    # Core hub
    pygame.draw.circle(ds,(*C2,240),(disc_r+2,disc_r+2),4)
    pygame.draw.circle(ds,(255,255,255,200),(disc_r+1,disc_r+1),2)
    surf.blit(ds,(x-disc_r-2,y-disc_r-2))

    # Bounce flash + cutting spark shower
    if abs(x - int(rect.x+rect.w*0.52)) < 12:
        bx_hit = int(rect.x+rect.w*0.52)
        radial_glow2(surf, bx_hit, rect.centery, 22, (255,255,220), C2, 140, 1.4)
        draw_spark_shower(surf, bx_hit, rect.centery, C,  n=20, max_len=14, seed=int(t*15), alpha=0.75)
        draw_spark_shower(surf, bx_hit, rect.centery, C2, n=10, max_len=8,  seed=int(t*15)+9, alpha=0.55)

# ── 22. Ion Disruptor ────────────────────────────────────────────────────────
def anim_ion_disruptor(surf, rect, t):
    C  = (145, 175, 255)
    C2 = (200, 220, 255)
    C3 = (80, 100, 220)
    period = 1.4

    f = frac(t, period)

    if f < 0.38:
        pf = f/0.38
        x = int(rect.x + pf*rect.w*0.58)
        y = rect.centery

        # EMP pulse wave rings around projectile
        for ring in range(3):
            rf = frac(t*2 + ring*0.33, 1.0)
            rr = int(6+rf*12)
            ra = int(100*(1-rf))
            rs = pygame.Surface((rr*2+4,rr*2+4),pygame.SRCALPHA)
            pygame.draw.circle(rs,(*C,ra),(rr+2,rr+2),rr,2)
            surf.blit(rs,(x-rr-2,y-rr-2))

        # Ion bolt body
        bs = pygame.Surface((22,14),pygame.SRCALPHA)
        pygame.draw.ellipse(bs,(*C3,220),(0,3,22,8))
        pygame.draw.ellipse(bs,(*C,200),(4,4,14,6))
        pygame.draw.ellipse(bs,(*C2,160),(8,5,8,4))
        pygame.draw.ellipse(bs,(255,255,255,140),(10,5,5,3))
        surf.blit(bs,(x-11,y-7))
        radial_glow(surf,x,y,10,C,80,2.5)

    else:
        # EMP detonation — digital corruption rings + fine debris
        ef = (f-0.38)/0.62
        cx2 = int(rect.x+rect.w*0.58)
        cy2 = rect.centery
        if ef < 0.20:
            bf = 1.0 - ef / 0.20
            draw_impact_burst(surf, cx2, cy2, C,  n=45, max_dist=22, seed=22,  alpha=bf * 0.8)
            draw_spark_shower(surf, cx2, cy2, C2, n=20, max_len=16, seed=23,   alpha=bf * 0.6)

        # Multiple expanding rings at different speeds
        for ring in range(4):
            rf = clamp(ef*1.5 - ring*0.15, 0, 1)
            if rf <= 0: continue
            rr = int((ring+1)*18*eout(rf))
            ra = int(180*(1-rf)*(1-ring*0.2))
            rs = pygame.Surface((rr*2+6,rr*2+6),pygame.SRCALPHA)
            pygame.draw.circle(rs,(*C,ra),(rr+3,rr+3),rr,3-ring if ring<3 else 1)
            pygame.draw.circle(rs,(*C2,ra//3),(rr+3,rr+3),rr+2,1)
            surf.blit(rs,(cx2-rr-3,cy2-rr-3))

        # Glitch sparks at impact
        for si in range(12):
            sr2 = rng(int(t*20)+si)
            sang = math.pi*2*si/12+ef*6
            sdist = int(20*ef)
            sx2 = cx2+int(math.cos(sang)*sdist)
            sy2 = cy2+int(math.sin(sang)*sdist)
            sa3 = int(200*(1-ef))
            ss2 = pygame.Surface((4,4),pygame.SRCALPHA)
            # Digital glitch colors
            gc = sr2.choice([C, C2, (255,255,255), C3])
            pygame.draw.rect(ss2,(*gc,sa3),(0,0,3,3))
            surf.blit(ss2,(sx2-1,sy2-1))

        # Target enemy slow-down visual
        if ef < 0.7:
            er = int(14*(1-ef/0.7))
            es2 = pygame.Surface((rect.w,rect.h),pygame.SRCALPHA)
            pygame.draw.circle(es2,(*C,int(60*(1-ef/0.7))),(cx2-rect.x,cy2-rect.y),er,2)
            surf.blit(es2,(rect.x,rect.y))

# ── 23. Gravity Bomb ─────────────────────────────────────────────────────────
def anim_gravity_bomb(surf, rect, t):
    C  = (175, 95, 255)
    C2 = (220, 150, 255)
    C3 = (60, 20, 100)
    period = 2.0

    f = frac(t, period)

    if f < 0.4:
        pf = eout(f/0.4)
        x = int(rect.x + pf*rect.w*0.6)
        y = rect.centery

        # Gravitational lensing effect — warped dots around bomb
        for gi in range(10):
            ga = math.pi*2*gi/10 + t*0.5
            gd = lerp(22, 14, pf)
            gx = x+int(math.cos(ga)*gd)
            gy = y+int(math.sin(ga)*gd*0.7)
            gs2 = pygame.Surface((5,5),pygame.SRCALPHA)
            pygame.draw.circle(gs2,(*C,100+int(80*pf)),(2,2),1)
            surf.blit(gs2,(gx-2,gy-2))

        # Bomb shell with event horizon core
        radial_glow(surf,x,y,20,C,100,2.0)
        bs = pygame.Surface((22,22),pygame.SRCALPHA)
        pygame.draw.circle(bs,(*C,210),(11,11),9)
        pygame.draw.circle(bs,(*C2,180),(11,11),6)
        # Black center (gravity well)
        pygame.draw.circle(bs,(0,0,0,240),(11,11),4)
        pygame.draw.circle(bs,(*C,100),(11,11),4,1)
        surf.blit(bs,(x-11,y-11))

    else:
        # SINGULARITY — pulls everything inward
        ef = (f-0.4)/0.6
        cx2 = int(rect.x+rect.w*0.6)
        cy2 = rect.centery

        # Black hole core
        bh_r = int(12*eout(min(ef*2,1)))
        if bh_r > 0:
            radial_glow(surf,cx2,cy2,bh_r+8,C,int(120*(1-ef)),1.5)
            bhs = pygame.Surface((bh_r*2+4,bh_r*2+4),pygame.SRCALPHA)
            pygame.draw.circle(bhs,(0,0,0,240),(bh_r+2,bh_r+2),bh_r)
            pygame.draw.circle(bhs,(*C,int(200*(1-ef))),(bh_r+2,bh_r+2),bh_r,3)
            surf.blit(bhs,(cx2-bh_r-2,cy2-bh_r-2))

        # Accretion disk — spiraling debris
        for di in range(16):
            da = math.pi*2*di/16 - ef*8
            dd = lerp(36, bh_r+4, ein(ef))
            dx2 = cx2+int(math.cos(da)*dd)
            dy2 = cy2+int(math.sin(da)*dd*0.5)
            dr2 = max(1,int(3*(1-ef)))
            da2 = int(200*(1-ef))
            ds2 = pygame.Surface((dr2*2+2,dr2*2+2),pygame.SRCALPHA)
            dc2 = col_lerp(C,C2,di/16)
            pygame.draw.circle(ds2,(*dc2,da2),(dr2+1,dr2+1),dr2)
            surf.blit(ds2,(dx2-dr2-1,dy2-dr2-1))

        # Gravitational shatter — fine debris spraying outward from singularity collapse
        if ef > 0.55 and ef < 0.75:
            collapse_a = 1.0 - abs(ef - 0.65) / 0.1
            draw_impact_burst(surf, cx2, cy2, C2, n=50, max_dist=28, seed=23, alpha=collapse_a * 0.7)
            draw_spark_shower(surf, cx2, cy2, C,  n=22, max_len=20, seed=24,  alpha=collapse_a * 0.5)

        # Gravitational wave rings
        for ri in range(3):
            wave_f = frac(ef*2+ri*0.33,1.0)
            rr2 = int(40*wave_f)
            ra2 = int(100*(1-wave_f))
            rs2 = pygame.Surface((rr2*2+4,rr2*2+4),pygame.SRCALPHA)
            pygame.draw.circle(rs2,(*C,ra2),(rr2+2,rr2+2),rr2,1)
            surf.blit(rs2,(cx2-rr2-2,cy2-rr2-2))

# ── 24. Void Fang ────────────────────────────────────────────────────────────
def anim_void_fang(surf, rect, t):
    C  = (175, 95, 255)
    C2 = (100, 40, 200)
    C3 = (220, 180, 255)
    C4 = (30, 0, 60)
    period = 1.2

    f = frac(t, period)

    # Dimensional tears in the background
    for tear in range(5):
        tr2 = rng(tear*31+int(t*3))
        tx2 = rect.x + tr2.randint(10, rect.w-10)
        ty2 = rect.centery + tr2.randint(-20,20)
        tl = tr2.randint(8,20)
        ta = int(tr2.uniform(40,120))
        ts2 = pygame.Surface((rect.w,rect.h),pygame.SRCALPHA)
        pygame.draw.line(ts2,(*C4,ta),(tx2-rect.x,ty2-rect.y),(tx2-rect.x,ty2+tl-rect.y),2)
        pygame.draw.line(ts2,(*C,ta//2),(tx2-rect.x+1,ty2-rect.y),(tx2+1-rect.x,ty2+tl-rect.y),1)
        surf.blit(ts2,(rect.x,rect.y))

    if f < 0.55:
        pf = eout(f/0.55)
        x = int(rect.x + pf*rect.w)
        y = rect.centery

        # Shadow realm blur — dark smear ahead of blade
        for sm in range(6):
            sx2 = x + sm*3
            sa3 = int(60*(1-sm/6))
            ss2 = pygame.Surface((4,16),pygame.SRCALPHA)
            ss2.fill((*C4,sa3))
            surf.blit(ss2,(sx2,y-8))

        # Void energy trail — dark purple rift
        for tr in range(10):
            tf2 = tr/10
            tx3 = x - int(tf2*28)
            ty3 = y + int(math.sin(tf2*math.pi+t*4)*6)
            ts3 = pygame.Surface((6,14),pygame.SRCALPHA)
            pygame.draw.line(ts3,(*C2,int(120*tf2)),(3,0),(3,14),3)
            pygame.draw.line(ts3,(*C,int(60*tf2)),(3,0),(3,14),1)
            surf.blit(ts3,(tx3-3,ty3-7))

        # Void Fang blade — curved energy blade shape
        blade_s = pygame.Surface((30,18),pygame.SRCALPHA)
        # Dark void body
        pygame.draw.polygon(blade_s,(*C4,240),[(0,9),(20,3),(30,9),(20,15)])
        # Energy edge
        pygame.draw.polygon(blade_s,(*C,200),[(0,9),(20,3),(22,9)])
        pygame.draw.polygon(blade_s,(*C2,180),[(0,9),(20,15),(22,9)])
        # Void particles
        for vi in range(6):
            vr2 = rng(int(t*20)+vi)
            vx2 = vr2.randint(0,29)
            vy2 = vr2.randint(0,17)
            blade_s.set_at((vx2,vy2),(*C3,180))
        # Bright cutting edge
        pygame.draw.line(blade_s,(255,220,255,220),(0,9),(30,9),1)
        surf.blit(blade_s,(x-15,y-9))
        radial_glow(surf,x,y,14,C,100,2.2)

    else:
        # Dimensional slash impact
        sf2 = (f-0.55)/0.45
        ex = rect.right-10
        ey = rect.centery
        for i in range(2):
            ang = math.radians(-40+i*80)
            sl = int(28*eout(sf2))
            ss2 = pygame.Surface((rect.w,rect.h),pygame.SRCALPHA)
            a2 = int(230*(1-sf2))
            pygame.draw.line(ss2,(*C,a2),
                             (ex-rect.x,ey-rect.y),
                             (ex-rect.x+int(math.cos(ang)*sl),ey-rect.y+int(math.sin(ang)*sl)),3)
            pygame.draw.line(ss2,(*C3,a2//2),
                             (ex-rect.x,ey-rect.y),
                             (ex-rect.x+int(math.cos(ang)*sl*0.7),ey-rect.y+int(math.sin(ang)*sl*0.7)),1)
            surf.blit(ss2,(rect.x,rect.y))
        # Void rift at center
        radial_glow2(surf, ex, ey, int(26*eout(sf2)), (220,180,255), C4, int(180*(1-sf2)), 1.6)
        radial_glow(surf,  ex, ey, int(14*eout(sf2)), C, int(200*(1-sf2)), 1.8)
        # Fine void shards spraying from the dimensional slash
        if sf2 < 0.25:
            draw_spark_shower(surf, ex, ey, C,  n=18, max_len=14, seed=int(t*12)+24, alpha=(1-sf2/0.25)*0.7)
            draw_impact_burst(surf, ex, ey, C3, n=22, max_dist=12, seed=int(t*12)+25, alpha=(1-sf2/0.25)*0.5)
        # Tear
        rift_s = pygame.Surface((4,int(30*eout(sf2))+2),pygame.SRCALPHA)
        rift_s.fill((*C4,int(220*(1-sf2))))
        surf.blit(rift_s,(ex-2,ey-int(15*eout(sf2))))

# ── 25. Hellfire Lance ───────────────────────────────────────────────────────
def anim_hellfire_lance(surf, rect, t):
    C  = (255, 75, 25)
    C2 = (255, 200, 50)
    C3 = (255, 120, 20)
    period = 1.3

    f = frac(t, period)

    if f < 0.55:
        pf = eout(f/0.55)
        x = int(rect.x + pf*rect.w)
        y = rect.centery

        # Fire particles in trail — proper physics
        for fi2 in range(14):
            fr2 = rng(int(t*12)+fi2)
            # Each particle has a birth position along the trail
            birth_f = fr2.uniform(0, pf*0.8)
            px = int(rect.x + birth_f*rect.w)
            # Rise with time
            age = (pf - birth_f) * 0.8
            py = y + fr2.randint(-6,6) - int(age*20*fr2.uniform(0.5,1.5))
            pr2 = max(1, int(fr2.uniform(3,7)*(1-age)))
            pa = int(fr2.uniform(120,200)*(1-age))
            if pa < 10: continue
            pc2 = col_lerp(C2,C,fr2.random())
            ps2 = pygame.Surface((pr2*2+2,pr2*2+2),pygame.SRCALPHA)
            pygame.draw.circle(ps2,(*pc2,pa),(pr2+1,pr2+1),pr2)
            surf.blit(ps2,(px-pr2-1,py-pr2-1))

        # Lance body — superheated gradient
        lance_s = pygame.Surface((36,14),pygame.SRCALPHA)
        for xi in range(36):
            # Heat color gradient along lance
            xf = xi/36
            hc = col_lerp(C3,C2,xf)
            pygame.draw.line(lance_s,(*hc,200),(xi,4),(xi,10),1)
        # Bright tip
        pygame.draw.polygon(lance_s,(*C2,240),[(36,7),(28,2),(28,12)])
        pygame.draw.polygon(lance_s,(255,255,200,200),[(36,7),(32,4),(30,5)])
        # Burning edge glow
        for bx2 in range(0,36,4):
            ba2 = int(100*abs(math.sin(t*8+bx2*0.3)))
            lance_s.set_at((bx2,3),(*C,ba2))
            lance_s.set_at((bx2,11),(*C,ba2))
        surf.blit(lance_s,(x-18,y-7))
        radial_glow(surf,x+14,y,12,C2,100,2.0)

    else:
        # Burn impact
        ef = (f-0.55)/0.45
        ex = rect.right-12
        ey = rect.centery
        if ef < 0.18:
            bf = 1.0 - ef / 0.18
            draw_impact_burst(surf, ex, ey, C,  n=52, max_dist=24, seed=25,   alpha=bf)
            draw_impact_burst(surf, ex, ey, C2, n=30, max_dist=16, seed=26,   alpha=bf * 0.65)
            draw_spark_shower(surf, ex, ey, C3, n=20, max_len=18, seed=27,   alpha=bf)
            radial_glow2(surf, ex, ey, int(28*bf), (255,255,200), C, int(220*bf), 1.1)
        if ef < 0.18:
            bf = 1.0 - ef / 0.18
            draw_impact_burst(surf, ex, ey, C,  n=52, max_dist=24, seed=25,  alpha=bf)
            draw_impact_burst(surf, ex, ey, C2, n=30, max_dist=16, seed=26,  alpha=bf * 0.65)
            draw_spark_shower(surf, ex, ey, C3, n=20, max_len=18,  seed=27,  alpha=bf)
            radial_glow2(surf, ex, ey, int(28*bf), (255,255,200), C, int(220*bf), 1.1)
        draw_explosion(surf,ex,ey,ef,24,C,sparks=14,seed=25)

        # Persistent burn pool with gradient glow + ember particles
        if ef > 0.3:
            bpf = (ef-0.3)/0.7
            pw2 = int(30*bpf)
            bps = pygame.Surface((pw2*2+4,14),pygame.SRCALPHA)
            for bxi in range(pw2*2):
                xnorm = abs(bxi-pw2)/(pw2+1)
                bxa = int(100*(1-xnorm))
                heat_c = col_lerp(C2, C, xnorm)
                bps.set_at((bxi,5),(*heat_c,bxa//2))
                bps.set_at((bxi,6),(*heat_c,bxa))
                bps.set_at((bxi,7),(*C,bxa//3))
            surf.blit(bps,(ex-pw2-2,ey+8))
            # Embers floating up from burn pool
            for ei3 in range(6):
                er2 = rng(int(t*6)+ei3)
                ember_x = ex + er2.randint(-pw2, pw2)
                ember_phase = frac(t * 0.8 + ei3 * 0.16, 1.0)
                ember_y = ey + 8 - int(ember_phase * 18)
                ea = int(160 * math.sin(ember_phase * math.pi))
                if ea > 15:
                    es3 = pygame.Surface((4,4), pygame.SRCALPHA)
                    ec3 = col_lerp(C, C2, er2.random())
                    pygame.draw.circle(es3, (*ec3, ea), (2, 2), 1)
                    surf.blit(es3, (ember_x-2, ember_y-2))

# ── 26. Loot Blaster ─────────────────────────────────────────────────────────
def anim_loot_blaster(surf, rect, t):
    C  = (255, 155, 45)
    C2 = (255, 220, 80)
    C3 = (200, 140, 30)
    period = 0.65

    for shot in range(4):
        f = frac(t*1.5 + shot*0.25, 1.0)
        if f > 0.92: continue
        x = int(rect.x + f*rect.w)
        y = rect.centery + int(math.sin(f*math.pi*2+shot*1.8)*12)

        # Spinning coin/credit chip
        spin = t*6 + shot*1.5
        coin_w = max(1, int(abs(math.cos(spin))*12))
        cs2 = pygame.Surface((14,14),pygame.SRCALPHA)
        # Face of coin (appears thinner when edge-on)
        pygame.draw.ellipse(cs2,(*C2,220),(7-coin_w//2,1,coin_w,12))
        if coin_w > 3:
            # $ symbol hint
            pygame.draw.ellipse(cs2,(*C3,180),(7-coin_w//2+2,3,coin_w-4,8))
            pygame.draw.line(cs2,(255,255,200,200),(7,2),(7,12),1)
        # Edge highlight
        pygame.draw.ellipse(cs2,(*C,200),(7-coin_w//2,1,coin_w,12),1)
        surf.blit(cs2,(x-7,y-7))
        radial_glow(surf,x,y,8,C2,int(80*(1-f*0.4)),2.5)

        # Glitter trail
        for gi in range(5):
            gf = gi/5
            gx = x - int(gf*20)
            gy = y + int(math.sin(t*5+shot+gi)*4)
            ga = int(120*(1-gf))
            gs2 = pygame.Surface((5,5),pygame.SRCALPHA)
            gc2 = col_lerp(C,C2,rng(shot*10+gi).random())
            pygame.draw.circle(gs2,(*gc2,ga),(2,2),1)
            surf.blit(gs2,(gx-2,gy-2))

    # Impact: coins exploding out from enemy
    if frac(t*1.5,1.0) > 0.85:
        ef2 = (frac(t*1.5,1.0)-0.85)/0.15
        ex2 = rect.right-10
        ey2 = rect.centery
        for ci in range(8):
            ca = math.pi*2*ci/8+ef2*2
            cd = int(20*ef2)
            cx2 = ex2+int(math.cos(ca)*cd)
            cy3 = ey2+int(math.sin(ca)*cd)
            cs3 = pygame.Surface((10,10),pygame.SRCALPHA)
            cw3 = max(1,int(abs(math.cos(t*5+ci))*8))
            pygame.draw.ellipse(cs3,(*C2,int(200*(1-ef2))),(5-cw3//2,1,cw3,8))
            surf.blit(cs3,(cx2-5,cy3-5))

# ── 27. Holy Lance ───────────────────────────────────────────────────────────
def anim_holy_lance(surf, rect, t):
    C  = (215, 175, 255)
    C2 = (255, 255, 220)
    C3 = (180, 140, 240)
    C4 = (255, 240, 200)
    period = 1.1

    f = frac(t, period)

    # Divine ambient — soft radiant particles drifting upward
    for di in range(8):
        dr2 = rng(int(t*5)+di*13)
        dx2 = rect.x + dr2.randint(4, rect.w-4)
        dy_base = rect.centery + dr2.randint(-20,20)
        drift = frac(t*0.3+dr2.random(),1.0)
        dy2 = int(dy_base - drift*30)
        da = int(dr2.uniform(60,140)*math.sin(drift*math.pi))
        if da < 5: continue
        ds2 = pygame.Surface((5,5),pygame.SRCALPHA)
        pygame.draw.circle(ds2,(*C4,da),(2,2),2)
        surf.blit(ds2,(dx2-2,dy2-2))

    if f < 0.55:
        pf = eout(f/0.55)
        x = int(rect.x + pf*rect.w)
        y = rect.centery

        # Holy lance — divine gradient
        lance_s = pygame.Surface((32,14),pygame.SRCALPHA)
        for xi in range(32):
            xf = xi/32
            # White-gold-purple gradient
            hc = col_lerp(C4,col_lerp(C,C3,xf),xf*0.5)
            pygame.draw.line(lance_s,(*hc,220),(xi,4),(xi,10),1)
        # Divine tip — bright flare
        pygame.draw.polygon(lance_s,(*C2,250),[(32,7),(23,2),(23,12)])
        pygame.draw.polygon(lance_s,(255,255,255,230),[(32,7),(28,4),(26,5)])
        # Holy particles orbiting lance
        for pi2 in range(6):
            pa2 = math.radians(pi2*60 + t*180)
            px = int(16+8*math.cos(pa2))
            py = int(7+3*math.sin(pa2))
            if 0<=px<32 and 0<=py<14:
                lance_s.set_at((px,py),(*C4,200))
        surf.blit(lance_s,(x-16,y-7))
        radial_glow(surf,x+12,y,12,C2,120,1.8)

    else:
        # Holy burst — radial divine rays
        hf = (f-0.55)/0.45
        ex = rect.right-10
        ey = rect.centery
        for ray in range(12):
            ra = math.radians(ray*30+hf*5)
            rl = int(26*eout(hf))
            rs2 = pygame.Surface((rect.w,rect.h),pygame.SRCALPHA)
            ra2 = int(220*(1-hf))
            rc = col_lerp(C,C2,ray/12)
            pygame.draw.line(rs2,(*rc,ra2),
                             (ex-rect.x,ey-rect.y),
                             (ex-rect.x+int(math.cos(ra)*rl),ey-rect.y+int(math.sin(ra)*rl)),
                             2 if ray%3==0 else 1)
            surf.blit(rs2,(rect.x,rect.y))
        radial_glow2(surf, ex, ey, int(32*eout(hf)), (255,255,255), C, int(200*(1-hf)), 1.2)
        radial_glow(surf,  ex, ey, int(18*eout(hf)), C2, int(220*(1-hf)), 1.4)
        # Fine divine sparks radiating from impact
        if hf < 0.30:
            draw_spark_shower(surf, ex, ey, C2, n=20, max_len=16, seed=int(t*10)+27, alpha=(1-hf/0.30)*0.7)
            draw_impact_burst(surf, ex, ey, C4, n=25, max_dist=12, seed=int(t*10)+28, alpha=(1-hf/0.30)*0.5)

# ── 28. Venom Spike ──────────────────────────────────────────────────────────
def anim_venom_spike(surf, rect, t):
    C  = (175, 255, 45)
    C2 = (80, 200, 20)
    C3 = (40, 100, 10)
    C4 = (220, 255, 100)
    period = 2.2

    f = frac(t, period)

    if f < 0.38:
        pf = eout(f/0.38)
        x = int(rect.x + pf*rect.w)
        y = rect.centery

        # Toxic dart — barbed, deadly looking
        # Dripping toxin trail
        for tr in range(8):
            tf2 = tr/8
            tx2 = x-int(tf2*24)
            drip_y = y+int(tf2*5*math.sin(t*6+tr))
            dr2 = int(3+tf2*4)
            da = int(80*(1-tf2))
            ds2 = pygame.Surface((dr2*2+2,dr2*2+2),pygame.SRCALPHA)
            pygame.draw.circle(ds2,(*C,da),(dr2+1,dr2+1),dr2)
            surf.blit(ds2,(tx2-dr2-1,drip_y-dr2-1))

        # Dart body
        dart_s = pygame.Surface((26,12),pygame.SRCALPHA)
        # Body
        pygame.draw.polygon(dart_s,(*C3,240),[(26,6),(18,1),(0,4),(0,8),(18,11)])
        pygame.draw.polygon(dart_s,(*C2,200),[(26,6),(20,2),(18,2)])
        pygame.draw.polygon(dart_s,(*C,180),[(26,6),(20,10),(18,10)])
        # Barbs
        for bx2 in [6,10,14]:
            pygame.draw.line(dart_s,(*C,200),(bx2,4),(bx2-4,1),1)
            pygame.draw.line(dart_s,(*C,200),(bx2,8),(bx2-4,11),1)
        # Venom drop at tip
        pygame.draw.circle(dart_s,(*C4,220),(25,6),2)
        surf.blit(dart_s,(x-13,y-6))
        radial_glow(surf,x+8,y,8,C,80,2.5)

    else:
        # Poison stacking at target
        tf3 = (f-0.38)/0.62
        stacks = int(tf3*5)
        tx2 = rect.right-14
        ty3 = rect.centery

        # Stack orbs
        for si in range(stacks):
            sx2 = tx2-22+si*11
            sy2 = ty3
            # Pulsing poison orb
            pr2 = int(4+2*math.sin(t*4+si))
            pa = int(180+60*math.sin(t*5+si*1.5))
            radial_glow(surf,sx2,sy2,pr2+4,C,pa//2,2.0)
            ss2 = pygame.Surface((pr2*2+2,pr2*2+2),pygame.SRCALPHA)
            pygame.draw.circle(ss2,(*C,pa),(pr2+1,pr2+1),pr2)
            pygame.draw.circle(ss2,(*C4,int(pa*0.7)),(pr2,pr2),max(1,pr2//2))
            surf.blit(ss2,(sx2-pr2-1,sy2-pr2-1))

            # Poison cloud around each stack
            for ci2 in range(4):
                ca2 = math.pi*2*ci2/4+t*(1+si*0.3)
                cd = int(8+4*math.sin(t*3+si))
                cx2 = sx2+int(math.cos(ca2)*cd)
                cy2 = sy2+int(math.sin(ca2)*cd*0.6)
                cs2 = pygame.Surface((5,5),pygame.SRCALPHA)
                pygame.draw.circle(cs2,(*C2,60),(2,2),2)
                surf.blit(cs2,(cx2-2,cy2-2))

        # FULL STACK EXPLOSION
        if stacks >= 5 and tf3 > 0.9:
            ef = (tf3-0.9)/0.1
            draw_explosion(surf,tx2,ty3,ef,28,C,sparks=16,seed=28)

# ── 29. Siege Breaker ────────────────────────────────────────────────────────
def anim_siege_breaker(surf, rect, t):
    C  = (95, 155, 195)
    C2 = (200, 220, 240)
    C3 = (50, 80, 110)
    period = 1.8

    f = frac(t, period)

    if f < 0.52:
        pf = eout(f/0.52)
        # TWO massive shells from two barrels
        for barrel in range(2):
            bx2 = int(rect.x + pf*rect.w)
            by2 = rect.centery + (barrel*2-1)*14

            # Heavy recoil smoke
            for tr in range(12):
                tf2 = tr/12
                tx2 = bx2-int(tf2*32)
                tr2 = int(5+tf2*12)
                ta = int(40*(1-tf2))
                sm = pygame.Surface((tr2*2+2,tr2*2+2),pygame.SRCALPHA)
                pygame.draw.circle(sm,(150,145,140,ta),(tr2+1,tr2+1),tr2)
                surf.blit(sm,(tx2-tr2-1,by2-tr2-1))

            # Demolition shell — huge and heavy
            shell_s = pygame.Surface((34,18),pygame.SRCALPHA)
            # Body
            pygame.draw.ellipse(shell_s,(*C3,240),(0,4,30,10))
            pygame.draw.ellipse(shell_s,(*C,220),(4,5,20,8))
            pygame.draw.ellipse(shell_s,(*C2,180),(16,5,12,8))
            # Tip
            pygame.draw.polygon(shell_s,(*C2,240),[(34,9),(24,4),(24,14)])
            pygame.draw.polygon(shell_s,(255,255,255,180),[(34,9),(28,5),(26,6)])
            # Structural rings
            for bnd in [8,16,23]:
                pygame.draw.line(shell_s,(*C,180),(bnd,4),(bnd,14),2)
            pygame.draw.rect(shell_s,(*C3,220),(0,4,5,10))
            surf.blit(shell_s,(bx2-17,by2-9))
            radial_glow(surf,bx2+12,by2,10,C,60,2.5)

    else:
        # Double impact explosion
        ef = (f-0.52)/0.48
        for barrel in range(2):
            by2 = rect.centery+(barrel*2-1)*14
            if ef < 0.18:
                bf = 1.0 - ef / 0.18
                draw_impact_burst(surf, rect.right-14, by2, C,  n=48, max_dist=26, seed=barrel*20+1, alpha=bf)
                draw_spark_shower(surf, rect.right-14, by2, C2, n=20, max_len=20,  seed=barrel*20+2, alpha=bf)
                radial_glow2(surf, rect.right-14, by2, int(30*bf), (255,255,220), C, int(210*bf), 1.2)
            draw_explosion(surf,rect.right-14,by2,ef,28,C,sparks=14,seed=barrel*20)

        # Concussive shockwave
        sr2 = int(60*eout(ef))
        sa3 = int(160*(1-ef))
        if sr2 > 0:
            for i in range(2):
                cy2 = rect.centery+(i*2-1)*14
                ss2 = pygame.Surface((sr2*2+4,sr2+4),pygame.SRCALPHA)
                pygame.draw.ellipse(ss2,(*C,sa3),(0,0,sr2*2,sr2),2)
                surf.blit(ss2,(rect.right-14-sr2-2,cy2-sr2//2-2))

# ── 30. Glitch Shot ──────────────────────────────────────────────────────────
def anim_glitch_shot(surf, rect, t):
    C  = (145, 195, 255)
    C2 = (255, 50, 80)
    C3 = (80, 255, 160)
    C4 = (255, 255, 80)
    period = 0.9

    f = frac(t, period)
    x = int(rect.x + f*rect.w)
    y = rect.centery

    # Screen glitch artifacts across full rect
    seed2 = int(t*18)
    for gi in range(6):
        gr2 = rng(seed2+gi*7)
        gx2 = rect.x + gr2.randint(0, rect.w-20)
        gy2 = rect.y + gr2.randint(0, rect.h-4)
        gw2 = gr2.randint(4, 20)
        ga = gr2.randint(20, 80)
        gc2 = gr2.choice([C,C2,C3,C4])
        gs2 = pygame.Surface((gw2,3),pygame.SRCALPHA)
        gs2.fill((*gc2,ga))
        surf.blit(gs2,(gx2,gy2))

    # Corruption trail — blocks of digital noise
    for tr in range(8):
        tf2 = tr/8
        tx2 = x - int(tf2*26)
        # Chromatic split
        for ch in range(3):
            tc2 = [C,C2,C3][ch]
            offset = (ch-1)*2
            ta = int(100*tf2*(1-f*0.3))
            ts2 = pygame.Surface((7,7),pygame.SRCALPHA)
            ts2.fill((*tc2,ta))
            surf.blit(ts2,(tx2-3+offset,y-3))

    # Glitch bolt — pixelated, corrupted shape
    radial_glow(surf,x,y,14,C,int(80*(1-f*0.3)),2.5)
    bolt_s = pygame.Surface((18,18),pygame.SRCALPHA)
    br2 = rng(seed2+99)
    # Core block
    pygame.draw.rect(bolt_s,(*C,230),(5,5,8,8))
    pygame.draw.rect(bolt_s,(255,255,255,200),(7,7,4,4))
    # Corrupted pixel noise
    for _ in range(20):
        bx2 = br2.randint(0,17)
        by2 = br2.randint(0,17)
        bc2 = br2.choice([C,C2,C3,C4,(255,255,255)])
        bolt_s.set_at((bx2,by2),(*bc2,200))
    # Digital artifacts
    for ah in range(3):
        aw2 = br2.randint(2,6)
        ax2 = br2.randint(0,12)
        ay2 = br2.randint(0,14)
        pygame.draw.rect(bolt_s,(*C2,160),(ax2,ay2,aw2,2))
    surf.blit(bolt_s,(x-9,y-9))

    # Target: enemy being hacked — shows error codes
    if f > 0.6:
        hf = (f-0.6)/0.4
        ex2 = rect.right-10
        ey2 = rect.centery
        radial_glow(surf,ex2,ey2,12,C2,int(120*hf),1.8)
        # Enemy icon corrupting
        es2 = pygame.Surface((18,18),pygame.SRCALPHA)
        pygame.draw.polygon(es2,(80,80,110,200),[(9,0),(18,9),(9,18),(0,9)])
        # Glitch lines
        for gl in range(4):
            ga2 = rng(seed2+gl).randint(40,160)
            pygame.draw.line(es2,(255,50,80,ga2),(0,gl*4),(18,gl*4),1)
        surf.blit(es2,(ex2-9,ey2-9))

# ── 31. Ram Driver ───────────────────────────────────────────────────────────
def anim_ram_driver(surf, rect, t):
    C  = (255, 195, 45)
    C2 = (255, 240, 150)
    C3 = (180, 130, 20)
    period = 0.8

    f = frac(t, period)

    # Ram projectile — accelerates rapidly, grows in size
    x = int(rect.x + ein3(f)*rect.w*0.72)
    y = rect.centery
    speed_factor = f*f*3  # visual speed perception

    # Kinetic pressure wave AHEAD of projectile
    if f > 0.2:
        pw = int((f-0.2)*rect.w*0.3)
        for pi2 in range(4):
            pfrac2 = pi2/4
            px2 = x + int(pfrac2*30)
            pr2 = int(pw*(1-pfrac2)*0.3)
            pa = int(80*(1-pfrac2)*(1-f))
            if pr2 < 1: continue
            ps2 = pygame.Surface((pr2*2+2,pr2*2+2),pygame.SRCALPHA)
            pygame.draw.circle(ps2,(*C,pa),(pr2+1,pr2+1),pr2,2)
            surf.blit(ps2,(px2-pr2-1,y-pr2-1))

    # Impact shockwave at current position
    for sr2 in range(3):
        swf = frac(t*4+sr2*0.33,1.0)
        swr = int(8+swf*20)
        swa = int(80*(1-swf)*f*f)
        sws = pygame.Surface((swr*2+4,swr*2+4),pygame.SRCALPHA)
        pygame.draw.circle(sws,(*C,swa),(swr+2,swr+2),swr,2)
        surf.blit(sws,(x-swr-2,y-swr-2))

    # Heavy blunt slug — grows with momentum
    slug_size = int(lerp(14, 24, f))
    slug_s = pygame.Surface((slug_size+16, slug_size+4), pygame.SRCALPHA)
    # Main body — blocky and massive
    pygame.draw.rect(slug_s,(*C3,240),(0,2,slug_size,slug_size))
    pygame.draw.rect(slug_s,(*C,220),(0,2,slug_size-4,slug_size))
    pygame.draw.rect(slug_s,(*C2,180),(2,3,slug_size-8,slug_size-4))
    # Forward ram face
    pygame.draw.polygon(slug_s,(*C,240),
                        [(slug_size,2),(slug_size+16,slug_size//2+2),(slug_size,slug_size+2)])
    pygame.draw.polygon(slug_s,(*C2,200),
                        [(slug_size,4),(slug_size+12,slug_size//2+2),(slug_size,slug_size)])
    # Structural bolts
    for bolt_y in [5, slug_size-4]:
        for bx2 in [4,8,12]:
            pygame.draw.circle(slug_s,(*C3,200),(bx2,bolt_y+2),2)
    surf.blit(slug_s,(x-slug_size//2,y-slug_size//2-2))
    radial_glow2(surf, x+slug_size//2+8, y, slug_size//2+4, (255,255,200), C,
                 int(120*f*f), 1.8)
    # Kinetic micro-debris spraying ahead when at full speed
    if f > 0.65:
        impact_a = (f - 0.65) / 0.35
        draw_spark_shower(surf, x + slug_size + 10, y, C2,
                          n=int(16 * impact_a * f), max_len=int(8 + f * 12),
                          seed=int(t * 25), alpha=impact_a * 0.6)
        draw_impact_burst(surf, x + slug_size + 8, y, C,
                          n=int(20 * impact_a), max_dist=int(10 + f * 8),
                          seed=int(t * 20) + 5, alpha=impact_a * 0.45)

# ── 32. Plasma Cutter ────────────────────────────────────────────────────────
def anim_plasma_cutter(surf, rect, t):
    C  = (255, 115, 195)
    C2 = (255, 60, 180)
    C3 = (200, 40, 160)
    C4 = (255, 200, 240)
    # Close-range weapon — energy builds up left, slash at center

    cx2 = rect.x + rect.w//3
    cy2 = rect.centery

    # Energy buildup field
    for fi2 in range(12):
        fa = math.pi*2*fi2/12 + t*2
        fr = int(16+5*math.sin(t*4+fi2))
        fx2 = cx2+int(math.cos(fa)*fr)
        fy2 = cy2+int(math.sin(fa)*fr*0.8)
        fs = pygame.Surface((5,5),pygame.SRCALPHA)
        pygame.draw.circle(fs,(*C3,int(80+60*math.sin(t*3+fi2))),(2,2),2)
        surf.blit(fs,(fx2-2,fy2-2))

    radial_glow(surf,cx2,cy2,22,C,80,2.2)

    # Slash arc — sweeping plasma blade
    slash_ang = math.sin(t*3)*60  # sweeping angle
    slash_len = 34
    for step in range(80):
        sf2 = step/80
        # Arc from -50deg to +50deg centered on slash_ang
        arc_ang = math.radians(slash_ang - 50 + sf2*100)
        ax2 = cx2 + int(math.cos(arc_ang)*slash_len*sf2)
        ay2 = cy2 + int(math.sin(arc_ang)*slash_len*sf2)

        # Multi-layer arc: outer glow → inner → white hot core
        for layer, (lr2, la, lc) in enumerate([
            (8, 30, C3),
            (5, 80, C),
            (3, 150, C2),
            (1, 240, C4),
        ]):
            ls = pygame.Surface((lr2*2+2,lr2*2+2),pygame.SRCALPHA)
            pygame.draw.circle(ls,(*lc,la),(lr2+1,lr2+1),lr2)
            surf.blit(ls,(ax2-lr2-1,ay2-lr2-1))

    # Heat distortion at blade edge — mini sparks
    for si2 in range(8):
        sa3 = math.radians(slash_ang-50+si2*12.5)
        sx2 = cx2+int(math.cos(sa3)*slash_len)
        sy2 = cy2+int(math.sin(sa3)*slash_len)
        radial_glow(surf,sx2,sy2,5,C4,int(120*abs(math.sin(t*6+si2))),2.0)

# ── 33. Ion Cannon ───────────────────────────────────────────────────────────
def anim_ion_cannon(surf, rect, t):
    C   = (45,  195, 255)
    C2  = (195, 240, 255)
    C3  = (20,  100, 180)
    C4  = (255, 255, 255)
    C5  = (0,   140, 220)
    CDARK = (0, 8, 32)
    period = 3.2

    f        = frac(t, period)
    charge_x = rect.x + 16
    charge_y = rect.centery

    if f < 0.55:
        # ── ORBITAL CHARGE — the whole cell becomes a capacitor ───────────────
        cf   = eout(f / 0.55)
        cf_r = f / 0.55

        # Background bleeds to deep space black as energy accumulates
        dark_a = int(cf * 180)
        dark_s = pygame.Surface((rect.w, rect.h), pygame.SRCALPHA)
        dark_s.fill((*CDARK, dark_a))
        surf.blit(dark_s, (rect.x, rect.y))

        # FULL-CELL field collapse — ALL rows converge toward charge_x
        pull = eout(cf * 1.05)
        for row in range(rect.h):
            rf_row = row / rect.h
            # Distance from vertical center affects convergence speed
            center_bias = 1.0 - abs(rf_row - 0.5) * 0.8
            conv     = int(rect.w * 0.52 * pull * center_bias)
            ly2      = rect.y + row
            # Gradient line: zero at edges → bright at convergence point
            ls_c = pygame.Surface((rect.w, 1), pygame.SRCALPHA)
            for xi_c in range(rect.w):
                cx_dist = abs(xi_c - (charge_x - rect.x))
                max_d   = max(conv, 1)
                if cx_dist > conv + 4: continue
                la_c = int(70 * cf * center_bias * max(0, 1-(cx_dist/max_d)**1.2))
                if la_c > 2:
                    lc_c = col_lerp(C3, C, cf)
                    ls_c.set_at((xi_c, 0), (*lc_c, la_c))
            surf.blit(ls_c, (rect.x, ly2))

        # 4 concentric particle spirals — 80 total, all funneling inward
        for ring in range(4):
            n_p   = 20
            spd   = 3.0 + ring * 1.8
            max_r = 58 - ring * 12
            for i in range(n_p):
                ang   = t * spd + i * math.pi*2/n_p + ring * 0.6
                rdist = lerp(max_r, 1, eout(cf)) * (0.75 + 0.25*math.sin(ang*1.7+t*3))
                px2   = int(charge_x + math.cos(ang) * rdist)
                py2   = int(charge_y + math.sin(ang) * rdist * 0.7)
                pr3   = max(1, int(3.5 - ring * 0.7))
                pc3   = [col_lerp(C3,C,cf), col_lerp(C,C2,cf),
                         col_lerp(C2,C4,cf), col_lerp(C4,C4,cf)][ring]
                pa3   = int(245 * cf * (1-ring*0.08))
                ps3   = pygame.Surface((pr3*2+2, pr3*2+2), pygame.SRCALPHA)
                pygame.draw.circle(ps3, (*pc3, pa3),(pr3+1,pr3+1),pr3)
                surf.blit(ps3, (px2-pr3-1, py2-pr3-1))

        # Capacitor struts — horizontal lines compressing from screen edges
        if cf > 0.25:
            strut_a = int((cf-0.25)/0.75 * 90)
            strut_len = int(lerp(rect.w*0.45, 8, cf))
            for sy3 in range(rect.y, rect.bottom, 7):
                for side in [-1, 1]:
                    sx3  = charge_x if side == 1 else charge_x
                    sw3  = strut_len
                    ss3  = pygame.Surface((sw3, 2), pygame.SRCALPHA)
                    ss3.fill((*C5, strut_a//3))
                    for spx3 in range(sw3):
                        pf3 = spx3/sw3
                        ss3.set_at((spx3,0), (*C3, int(strut_a * (1-pf3)**1.5)))
                    if side == -1:
                        surf.blit(ss3, (charge_x - sw3, sy3))
                    else:
                        ss3_flip = pygame.transform.flip(ss3, True, False)
                        surf.blit(ss3_flip, (charge_x, sy3))

        # Wild crackling arcs — filling half the cell at full charge
        if cf > 0.40:
            arc_cf2 = (cf - 0.40) / 0.60
            n_arcs  = int(arc_cf2 * 16)
            for ai3 in range(n_arcs):
                as3   = int(t*50) + ai3*23
                spread = int(lerp(16, rect.h//2, arc_cf2))
                ax1_  = charge_x + rng(as3).randint(-spread//3, spread//3)
                ay1_  = charge_y + rng(as3+1).randint(-spread, spread)
                ax2_  = charge_x + rng(as3+2).randint(-spread*2, spread//2)
                ay2_  = charge_y + rng(as3+3).randint(-spread, spread)
                arc_c = C4 if ai3 % 3 == 0 else (C2 if ai3 % 3 == 1 else C)
                draw_lightning(surf, ax1_, ay1_, ax2_, ay2_,
                               arc_c, seed=as3, segs=8, jitter=10, branches=2)

        # Central accumulator — swells to fill most of the cell at peak
        acc_r = int(lerp(3, rect.h//2 - 2, eout(cf * 1.08)))
        radial_glow2(surf, charge_x, charge_y, acc_r,      C3, C5, int(160*cf), 0.80)
        radial_glow2(surf, charge_x, charge_y, acc_r*2//3, C5, C,  int(210*cf), 0.72)
        radial_glow2(surf, charge_x, charge_y, acc_r//2,   C,  C2, int(240*cf), 0.65)
        radial_glow( surf, charge_x, charge_y, acc_r//4,   C4,     int(255*cf), 0.55)

        # Pulsing capacity rings — 6 rings at increasing speeds
        for ri2 in range(6):
            r_ph  = frac(t*(2.5+ri2*0.4) + ri2*0.17, 1.0)
            rr3   = int(8 + r_ph * 48 * cf)
            ra3   = int(120 * cf * (1-r_ph)**1.8)
            if ra3 < 5 or rr3 < 3: continue
            rs3   = pygame.Surface((rr3*2+6, rr3*2+6), pygame.SRCALPHA)
            pygame.draw.circle(rs3, (*C2, ra3),  (rr3+3,rr3+3), rr3, 2)
            pygame.draw.circle(rs3, (*C4, ra3//3),(rr3+3,rr3+3), rr3+1, 1)
            surf.blit(rs3, (charge_x-rr3-3, charge_y-rr3-3))

        # Edge flare when charge goes critical
        if cf > 0.80:
            crit_a = int((cf-0.80)/0.20 * 110)
            for edge_x in range(rect.x, rect.right, 12):
                for ey_off, h_off in [(rect.y, 5), (rect.bottom-5, 5)]:
                    cs4 = pygame.Surface((12, 5), pygame.SRCALPHA)
                    cs4.fill((*C, crit_a))
                    surf.blit(cs4, (edge_x, ey_off))
            for edge_y in range(rect.y, rect.bottom, 12):
                for ex_off in [rect.x, rect.right-5]:
                    cs5 = pygame.Surface((5, 12), pygame.SRCALPHA)
                    cs5.fill((*C2, crit_a//2))
                    surf.blit(cs5, (ex_off, edge_y))

    else:
        # ── ORBITAL FIRE — city-killer beam ──────────────────────────────────
        rf    = (f - 0.55) / 0.45
        rf_e  = eout(rf)
        beam_a = int(255 * (1 - rf**1.2))

        # Cell-filling muzzle SUPERNOVA — perpendicular overpressure
        if rf < 0.5:
            blast_f = 1 - rf/0.5
            blast_h = int(rect.h * blast_f * 0.96)
            blast_s = pygame.Surface((rect.w, rect.h), pygame.SRCALPHA)
            for brow in range(blast_h//2):
                bfr  = brow / max(blast_h//2, 1)
                ba_  = int(200 * (1-bfr**0.7) * blast_f)
                bc_  = col_lerp(C4, C3, bfr)
                for yset in [charge_y - rect.y - brow, charge_y - rect.y + brow]:
                    pygame.draw.line(blast_s, (*bc_, ba_),
                        (0, yset), (int(rect.w * (1-bfr*0.3)), yset), 1)
            surf.blit(blast_s, (rect.x, rect.y))

        # Origin nova — fills left side of cell
        nova_r = int(lerp(rect.h//2+4, 6, rf_e))
        radial_glow2(surf, charge_x, charge_y, nova_r*2,   CDARK,C3, int(80*(1-rf_e)), 0.5)
        radial_glow2(surf, charge_x, charge_y, nova_r,     C4,   C,  int(255*(1-rf_e)), 0.65)
        radial_glow2(surf, charge_x, charge_y, nova_r//2,  C4,   C4, int(240*(1-rf)),   0.5)

        # 6-layer beam — diffuse cosmic haze → white-hot 1px spine
        draw_beam(surf, charge_x, charge_y, rect.right, charge_y,
                  C3,  core_w=1, glow_w=rect.h,   glow_a=beam_a//14, core_a=0, flicker_t=t)
        draw_beam(surf, charge_x, charge_y, rect.right, charge_y,
                  C3,  core_w=1, glow_w=64,   glow_a=beam_a//8,  core_a=0, flicker_t=t*1.05)
        draw_beam(surf, charge_x, charge_y, rect.right, charge_y,
                  C5,  core_w=2, glow_w=44,   glow_a=beam_a//5,  core_a=0, flicker_t=t*1.15)
        draw_beam(surf, charge_x, charge_y, rect.right, charge_y,
                  C,   core_w=4, glow_w=26,   glow_a=beam_a//3,  core_a=beam_a, flicker_t=t)
        draw_beam(surf, charge_x, charge_y, rect.right, charge_y,
                  C2,  core_w=2, glow_w=12,   glow_a=beam_a//2,  core_a=int(beam_a*0.92), flicker_t=t*1.6)
        draw_beam(surf, charge_x, charge_y, rect.right, charge_y,
                  C4,  core_w=1, glow_w=4,    glow_a=beam_a//4,  core_a=int(beam_a*0.88), flicker_t=t*2.4)

        # Ion wavefronts traveling at c
        n_fronts = 7
        for wf2 in range(n_fronts):
            wph = frac(t * 5.5 + wf2/n_fronts, 1.0)
            wx2 = int(charge_x + wph * rect.w * 0.92)
            fh  = int((14 - wph*10) * (1-rf*0.6))
            if fh < 2: continue
            for wy2 in range(-fh, fh+1):
                wf3 = abs(wy2)/fh
                wa2 = int(beam_a * 0.6 * (1-wf3**1.5))
                if wa2 < 5: continue
                wps = pygame.Surface((4,2),pygame.SRCALPHA)
                wps.fill((*C4, wa2))
                surf.blit(wps, (wx2-2, charge_y+wy2-1))

        # Extreme ionization — plasma boiling off in all directions
        for xi3 in range(0, rect.w, 3):
            if rng(int(t*90)+xi3).random() > 0.42: continue
            turb_r = rng(xi3*2+1)
            cy3    = charge_y + turb_r.randint(-16, 16)
            radial_glow(surf, charge_x+xi3, cy3, 8, C2, int(180*(1-rf)), 1.5)

        # Perpendicular ejecta — ionized plasma spraying tall from beam
        if rf < 0.5:
            jet_a2 = eout(1-rf/0.5)
            for j_i in range(10):
                j_x   = charge_x + rng(j_i*7+int(t*25)).randint(0, int(rect.w*0.75))
                j_dir = -1 if j_i%2==0 else 1
                j_len = rng(j_i*13+int(t*18)).randint(10, int(rect.h*0.45))
                for jd in range(j_len):
                    jf2  = jd/j_len
                    jpa2 = int(190*(1-jf2**0.8)*jet_a2)
                    jw2  = max(1, int(3*(1-jf2)*jet_a2))
                    jc2  = col_lerp(C4, C5, jf2*0.9)
                    jps2 = pygame.Surface((jw2*2+2, 3), pygame.SRCALPHA)
                    jps2.fill((*jc2, jpa2))
                    surf.blit(jps2, (j_x-jw2-1, charge_y+j_dir*(jd+2)-1))

        # TERMINUS — target vaporization fills right side of cell
        tx2  = rect.right - 5
        ty2  = charge_y
        t_r  = int(lerp(rect.h * 0.62, 10, rf_e))
        radial_glow2(surf, tx2, ty2, t_r*2,   CDARK, C3, int(90*(1-rf_e)),   0.55)
        radial_glow2(surf, tx2, ty2, t_r,     C4,    C,  int(255*(1-rf)),     0.68)
        radial_glow2(surf, tx2, ty2, t_r*2//3,C4,    C2, int(240*(1-rf_e)),   0.6)
        radial_glow2(surf, tx2, ty2, t_r//3,  C4,    C4, int(220*(1-rf_e**2)),0.5)
        if rf < 0.32:
            bf2 = 1.0 - rf/0.32
            draw_impact_burst(surf, tx2, ty2, C4,  n=100, max_dist=58, seed=33, alpha=bf2)
            draw_impact_burst(surf, tx2, ty2, C2,  n=65,  max_dist=40, seed=34, alpha=bf2*0.8)
            draw_impact_burst(surf, tx2, ty2, C,   n=45,  max_dist=24, seed=38, alpha=bf2*0.6)
            draw_spark_shower(surf, tx2, ty2, C4,  n=55,  max_len=48,  seed=35, alpha=bf2)
            draw_spark_shower(surf, tx2, ty2, C2,  n=30,  max_len=30,  seed=39, alpha=bf2*0.7)
            draw_ring_burst(surf, tx2, ty2, C4, rings=7, max_r=rect.h//2+4,
                            progress=rf*0.9, alpha=230, seed=36)
            draw_ring_burst(surf, tx2, ty2, C2, rings=5, max_r=int(rect.h*0.38),
                            progress=rf*1.1, alpha=170, seed=37)


# ── 34. Cluster Bomb ─────────────────────────────────────────────────────────
def anim_cluster_bomb(surf, rect, t):
    C  = (255, 155, 35)
    C2 = (255, 210, 80)
    C3 = (200, 80, 20)
    period = 2.0

    f = frac(t, period)

    if f < 0.38:
        pf = eout(f/0.38)
        x = int(rect.x + pf*rect.w*0.55)
        y = rect.centery

        # Cluster bomb — rotund, ominous
        # Smoke rings
        for tr in range(6):
            tf2 = tr/6
            tx2 = x-int(tf2*24)
            tr2 = int(4+tf2*8)
            ta = int(35*(1-tf2))
            sm = pygame.Surface((tr2*2+2,tr2*2+2),pygame.SRCALPHA)
            pygame.draw.circle(sm,(150,145,140,ta),(tr2+1,tr2+1),tr2)
            surf.blit(sm,(tx2-tr2-1,y-tr2-1))

        bs = pygame.Surface((26,22),pygame.SRCALPHA)
        # Main bomb body
        pygame.draw.ellipse(bs,(*C3,240),(0,3,26,16))
        pygame.draw.ellipse(bs,(*C,220),(3,4,18,14))
        pygame.draw.ellipse(bs,(*C2,180),(6,6,10,10))
        # Fuse
        pygame.draw.line(bs,(200,200,200,220),(13,3),(13,0),2)
        # Fuse spark
        spark_f = frac(t*3,1.0)
        sx2 = int(13+spark_f*3)
        sy2 = int(spark_f*(-3))
        pygame.draw.circle(bs,(255,220,100,220),(sx2,sy2+3),3)
        # Warning stripes
        for bnd in [4,12,20]:
            pygame.draw.line(bs,(*C3,200),(bnd,3),(bnd,19),2)
        surf.blit(bs,(x-13,y-11))
        radial_glow(surf,x,y,14,C,60,2.5)

    else:
        # CLUSTER SPLIT — parent bomb splits into 5 submunitions
        sf3 = (f-0.38)/0.62
        ox = int(rect.x+rect.w*0.55)
        oy = rect.centery

        angles = [-55, -27, 0, 27, 55]
        for i, ang in enumerate(angles):
            ra = math.radians(ang)
            dist = int(42*eout(sf3))
            mx = ox+int(math.cos(ra)*dist)
            my = oy+int(math.sin(ra)*dist)

            # Sub-munition in flight
            if sf3 < 0.7:
                ss2 = pygame.Surface((12,10),pygame.SRCALPHA)
                pygame.draw.ellipse(ss2,(*C,220),(0,2,12,6))
                pygame.draw.ellipse(ss2,(*C2,180),(7,3,5,4))
                surf.blit(ss2,(mx-6,my-5))
                radial_glow(surf,mx,my,6,C,60,2.5)
                # Trail
                for tr2 in range(4):
                    tf2 = tr2/4
                    tx2 = int(ox+(mx-ox)*(1-tf2*0.5))
                    ty2 = int(oy+(my-oy)*(1-tf2*0.5))
                    ts2 = pygame.Surface((6,6),pygame.SRCALPHA)
                    pygame.draw.circle(ts2,(*C,int(60*(1-tf2))),(3,3),2)
                    surf.blit(ts2,(tx2-3,ty2-3))

            # Sub-explosion
            if sf3 > 0.65:
                ef = (sf3-0.65)/0.35
                if ef < 0.22:
                    bf = 1.0 - ef / 0.22
                    draw_impact_burst(surf, mx, my, C,  n=28, max_dist=14, seed=i*13+1, alpha=bf)
                    draw_spark_shower(surf, mx, my, C2, n=12, max_len=10,  seed=i*13+2, alpha=bf)
                draw_explosion(surf,mx,my,ef,16,C,sparks=8,smoke=False,seed=i*13)

# ── 35. Napalm Launcher ──────────────────────────────────────────────────────
def anim_napalm_launcher(surf, rect, t):
    C  = (255, 75, 15)
    C2 = (255, 190, 40)
    C3 = (200, 50, 10)
    period = 1.6

    f = frac(t, period)

    if f < 0.32:
        pf = eout(f/0.32)
        x = int(rect.x + pf*rect.w*0.58)
        y = rect.centery

        # Incendiary round — glowing
        ps = pygame.Surface((18,14),pygame.SRCALPHA)
        pygame.draw.ellipse(ps,(*C3,240),(0,3,18,8))
        pygame.draw.ellipse(ps,(*C,220),(3,4,11,6))
        pygame.draw.polygon(ps,(*C2,240),[(18,7),(12,2),(12,12)])
        pygame.draw.polygon(ps,(255,255,200,200),[(18,7),(15,4),(14,5)])
        surf.blit(ps,(x-9,y-7))
        radial_glow(surf,x+6,y,10,C2,100,2.0)

        # Fire wake
        for fi2 in range(8):
            fr2 = rng(int(t*15)+fi2)
            fx2 = x-fr2.randint(2,22)
            fy2 = y+fr2.randint(-5,5)
            fs = int(fr2.uniform(2,5))
            fa = fr2.randint(80,180)
            fcs = pygame.Surface((fs*2+2,fs*2+2),pygame.SRCALPHA)
            fc2 = fr2.choice([C,C2,(255,120,20)])
            pygame.draw.circle(fcs,(*fc2,fa),(fs+1,fs+1),fs)
            surf.blit(fcs,(fx2-fs-1,fy2-fs-1))

    else:
        # SPREADING NAPALM POOL
        pf2 = (f-0.32)/0.68
        cx2 = int(rect.x+rect.w*0.58)
        cy2 = rect.bottom - 14
        if pf2 < 0.20:
            bf = 1.0 - pf2 / 0.20
            draw_impact_burst(surf, cx2, cy2, C,  n=48, max_dist=22, seed=35,  alpha=bf)
            draw_impact_burst(surf, cx2, cy2, C2, n=28, max_dist=14, seed=36,  alpha=bf * 0.65)
            draw_spark_shower(surf, cx2, cy2, C2, n=18, max_len=16,  seed=37,  alpha=bf)
        # Ignition burst in first 20%
        if pf2 < 0.20:
            bf = 1.0 - pf2 / 0.20
            draw_impact_burst(surf, cx2, cy2, C,  n=48, max_dist=22, seed=35,  alpha=bf)
            draw_impact_burst(surf, cx2, cy2, C2, n=28, max_dist=14, seed=36,  alpha=bf * 0.65)
            draw_spark_shower(surf, cx2, cy2, C2, n=18, max_len=16, seed=37,  alpha=bf)

        # Pool width grows
        pw2 = max(8, int(55*eout(pf2)))
        # Draw animated fire pool
        for px2 in range(-pw2, pw2+1, 2):
            # Each column of flame
            flame_h = int((8+6*abs(math.sin(px2*0.15+t*4+px2*0.08)))*eout(pf2))
            flame_h = max(0,min(flame_h,28))
            if flame_h < 2: continue
            for fy2 in range(flame_h):
                ff2 = fy2/flame_h
                fc2 = col_lerp(C2,C,ff2)
                if ff2 > 0.8: fc2 = col_lerp(C3,(20,20,20),((ff2-0.8)/0.2))
                fa = int((1-ff2)*200*(1-pf2*0.2))
                if fa < 5: continue
                fp = pygame.Surface((3,3),pygame.SRCALPHA)
                fp.set_at((1,1),(*fc2,fa))
                surf.blit(fp,(cx2+px2-1,cy2-fy2-1))

        # Smoke rising from pool
        for si2 in range(8):
            sr2 = rng(int(t*6)+si2)
            sx2 = cx2+sr2.randint(-pw2+4,pw2-4)
            ry = cy2-28-int(pf2*25*sr2.random())
            srr = sr2.randint(5,12)
            sa3 = int(40*sr2.random()*(1-pf2*0.5))
            sm2 = pygame.Surface((srr*2+2,srr*2+2),pygame.SRCALPHA)
            pygame.draw.circle(sm2,(100,90,80,sa3),(srr+1,srr+1),srr)
            surf.blit(sm2,(sx2-srr-1,ry-srr-1))

        # Pool base glow
        radial_glow(surf,cx2,cy2,pw2*0.5,C,int(80*eout(pf2)),1.5)

# ── 36. Frost Ray ────────────────────────────────────────────────────────────
def anim_frost_ray(surf, rect, t):
    C  = (145, 215, 255)
    C2 = (220, 245, 255)
    C3 = (60,  150, 210)
    C4 = (255, 255, 255)
    C5 = (180, 230, 255)
    # Sustained cryo beam — continuous freeze with growing ice crystal formations

    # --- BEAM (fixed pixel-by-pixel) ---
    s = pygame.Surface((rect.w, rect.h), pygame.SRCALPHA)
    mid = rect.h // 2
    # Pre-compute layers: (half_thickness, peak_alpha, color)
    layers = [
        (13, 12,  C3),
        (9,  40,  C3),
        (5,  90,  C),
        (3,  160, C),
        (2,  210, C2),
        (1,  245, C4),
    ]
    for xi in range(rect.w):
        xf = xi / max(rect.w - 1, 1)
        # Cold beam barely undulates — crystalline stillness
        wave  = math.sin(xi * 0.065 + t * 3.5) * 2.8
        wave += math.sin(xi * 0.14  - t * 2.0) * 1.2
        # Slight gravity sag toward right end
        sag   = xf * xf * 2.5
        cy    = mid + int(wave + sag)
        # Pulsing breath
        pulse = 0.88 + 0.12 * math.sin(t * 4.2 + xi * 0.03)
        for half_w, peak_a, dc in layers:
            for dy in range(-half_w, half_w + 1):
                ypos = cy + dy
                if 0 <= ypos < rect.h:
                    ratio  = abs(dy) / half_w if half_w > 0 else 0
                    alpha  = int(peak_a * (1.0 - ratio ** 1.6) * pulse)
                    if alpha < 2:
                        continue
                    existing = s.get_at((xi, ypos))
                    new_a    = min(255, existing[3] + alpha)
                    s.set_at((xi, ypos), (*dc, new_a))
    surf.blit(s, (rect.x, rect.y))

    # --- FROST MIST along beam path ---
    r_mist = random.Random(int(t * 7))
    for mi in range(10):
        mx_pos = rect.x + r_mist.randint(8, rect.w - 8)
        xf2    = (mx_pos - rect.x) / max(rect.w - 1, 1)
        wave2  = math.sin(mx_pos * 0.065 + t * 3.5) * 2.8
        my_pos = rect.centery + int(wave2)
        mr     = r_mist.randint(4, 10)
        ma     = int(r_mist.uniform(18, 55))
        ms     = pygame.Surface((mr*2+2, mr*2+2), pygame.SRCALPHA)
        pygame.draw.circle(ms, (*C2, ma), (mr+1, mr+1), mr)
        surf.blit(ms, (mx_pos - mr - 1, my_pos - mr - 1))

    # --- ICE CRYSTALS growing along beam ---
    n_crystals = 6
    for ci in range(n_crystals):
        # Each crystal grows in then fades out on a staggered cycle
        crystal_phase = frac(t * 0.38 + ci / n_crystals, 1.0)
        grow  = clamp(crystal_phase * 4.0, 0, 1)
        decay = clamp((crystal_phase - 0.75) * 4.0, 0, 1)
        scale = eout(grow) * (1.0 - decay)
        if scale < 0.04:
            continue

        cxpos  = rect.x + int(rect.w * (ci + 0.5) / n_crystals)
        xf3    = (cxpos - rect.x) / max(rect.w - 1, 1)
        wave3  = math.sin(cxpos * 0.065 + t * 3.5) * 2.8
        cypos  = rect.centery + int(wave3)
        arm_max = int(8 * scale)
        if arm_max < 2:
            continue

        cs     = pygame.Surface((arm_max*3, arm_max*3), pygame.SRCALPHA)
        oc     = arm_max + arm_max // 2
        a_crys = int(220 * scale)

        for arm in range(6):
            aa   = math.radians(arm * 60 + ci * 15 + crystal_phase * 8)
            alen = int(arm_max * (0.75 + 0.25 * math.sin(crystal_phase * math.pi * 2 + arm)))
            ex2  = oc + int(math.cos(aa) * alen)
            ey2  = oc + int(math.sin(aa) * alen)
            pygame.draw.line(cs, (*C2, a_crys), (oc, oc), (ex2, ey2), 1)
            # Sub-branches (2 per arm)
            for sub in range(2):
                sub_aa  = aa + math.radians(30 if sub == 0 else -30)
                sub_len = max(1, alen // 2)
                sub_sx  = oc + int(math.cos(aa) * (alen * 0.5))
                sub_sy  = oc + int(math.sin(aa) * (alen * 0.5))
                sub_ex  = sub_sx + int(math.cos(sub_aa) * sub_len)
                sub_ey  = sub_sy + int(math.sin(sub_aa) * sub_len)
                pygame.draw.line(cs, (*C5, int(a_crys * 0.65)), (sub_sx, sub_sy), (sub_ex, sub_ey), 1)
            # Tip facet dot
            pygame.draw.circle(cs, (*C4, min(255, a_crys + 30)), (ex2, ey2), 1)
        # Core ice nucleus
        nuc_r = max(1, int(3 * scale))
        pygame.draw.circle(cs, (*C4, min(255, a_crys + 50)), (oc, oc), nuc_r)
        pygame.draw.circle(cs, (200, 245, 255, int(a_crys * 0.5)), (oc, oc), nuc_r + 2)
        surf.blit(cs, (cxpos - oc, cypos - oc))

    # --- SNOWFLAKE PARTICLES drifting off beam ---
    for pi in range(12):
        r_snow = rng(pi * 37 + int(t * 5))
        phase  = frac(t * 0.6 + pi * (1.0 / 12), 1.0)
        px_    = rect.x + r_snow.randint(0, rect.w)
        drift  = math.sin(phase * math.pi * 2 + pi * 0.7) * 6
        xf4    = (px_ - rect.x) / max(rect.w - 1, 1)
        wave4  = math.sin(px_ * 0.065 + t * 3.5) * 2.8
        py_    = rect.centery + int(wave4) + int((phase - 0.5) * 28) + int(drift)
        pa     = int(160 * math.sin(phase * math.pi))
        if pa < 10:
            continue
        snow_s = pygame.Surface((8, 8), pygame.SRCALPHA)
        for arm in range(6):
            sa = math.radians(arm * 60)
            pygame.draw.line(snow_s, (*C2, pa), (4, 4), (4 + int(math.cos(sa)*3), 4 + int(math.sin(sa)*3)), 1)
        pygame.draw.circle(snow_s, (*C4, pa), (4, 4), 1)
        surf.blit(snow_s, (px_ - 4, py_ - 4))

    # --- FREEZE IMPACT at right end ---
    fx2  = rect.right - 5
    fy2  = rect.centery
    pulse2 = 0.85 + 0.15 * math.sin(t * 6.5)
    radial_glow2(surf, fx2, fy2, 28, (240, 255, 255), C3, int(160 * pulse2), 1.3)
    radial_glow(surf,  fx2, fy2, 16, C2, int(140 * pulse2), 1.6)
    # Freeze burst micro-shards continuously ejecting at contact
    draw_impact_burst(surf, fx2, fy2, C2, n=22, max_dist=16,
                      seed=int(t * 10), alpha=0.45 * pulse2)
    draw_spark_shower(surf, fx2, fy2, C4, n=10, max_len=10,
                      seed=int(t * 10) + 5, alpha=0.35 * pulse2)
    # Small frozen debris pieces
    for di in range(5):
        dr2   = rng(int(t * 8) + di * 13)
        d_ang = dr2.uniform(0, math.pi * 2)
        d_len = dr2.uniform(8, 20)
        dpx   = int(fx2 + math.cos(d_ang) * d_len)
        dpy   = int(fy2 + math.sin(d_ang) * d_len)
        dps   = pygame.Surface((6, 6), pygame.SRCALPHA)
        pygame.draw.polygon(dps, (*C2, int(dr2.uniform(80, 180))), [(3,0),(6,3),(3,6),(0,3)])
        surf.blit(dps, (dpx - 3, dpy - 3))

    # --- MUZZLE COLD BREATH at left ---
    mx2   = rect.x + 6
    my2   = rect.centery
    pulse3 = 0.8 + 0.2 * math.sin(t * 5.1)
    radial_glow2(surf, mx2, my2, 20, (200, 245, 255), C3, int(130 * pulse3), 1.5)
    radial_glow(surf,  mx2, my2, 10, C, int(110 * pulse3), 1.8)
    # Condensation rings pulsing outward from muzzle
    for ri in range(3):
        rf2  = frac(t * 2.5 + ri * 0.33, 1.0)
        rr2  = int(6 + rf2 * 18)
        ra2  = int(70 * (1 - rf2))
        rs2  = pygame.Surface((rr2*2+4, rr2*2+4), pygame.SRCALPHA)
        pygame.draw.circle(rs2, (*C2, ra2), (rr2+2, rr2+2), rr2, 1)
        surf.blit(rs2, (mx2 - rr2 - 2, my2 - rr2 - 2))


# ── 37. Lightning Chain ──────────────────────────────────────────────────────
def anim_lightning_chain(surf, rect, t):
    C  = (255, 255, 95)
    C2 = (255, 230, 40)
    C3 = (200, 180, 20)
    C4 = (255, 255, 200)

    # 4 enemies arranged realistically
    enemies = [
        (rect.x+20,  rect.centery-18),
        (rect.x+48,  rect.centery+15),
        (rect.x+86,  rect.centery-10),
        (rect.right-20, rect.centery+8),
    ]

    # Draw enemies with damage feedback (flashing when struck)
    for ei2, (ex2,ey2) in enumerate(enemies):
        strike_phase = frac(t*3+ei2*0.25,1.0)
        flash_a = int(80*math.sin(strike_phase*math.pi)**2)
        # Body
        es2 = pygame.Surface((20,20),pygame.SRCALPHA)
        pygame.draw.polygon(es2,(80,80,110,200),[(10,0),(20,10),(10,20),(0,10)])
        # Flash overlay
        if flash_a > 20:
            pygame.draw.polygon(es2,(*C,flash_a),[(10,0),(20,10),(10,20),(0,10)])
        surf.blit(es2,(ex2-10,ey2-10))

    # Multi-fork chain lightning between all enemies
    seed2 = int(t*22)
    for i in range(len(enemies)-1):
        ex1,ey1 = enemies[i]
        ex2,ey2 = enemies[i+1]
        # Main bolt
        draw_lightning(surf,ex1,ey1,ex2,ey2,C,seed=seed2+i*5,segs=16,jitter=10,branches=4)
        # Secondary weaker fork
        if i < len(enemies)-2:
            ex3,ey3 = enemies[i+2]
            draw_lightning(surf,ex1,ey1,ex3,ey3,C3,seed=seed2+i*17,segs=10,jitter=6,branches=1)

    # Source — player's weapon fires from left
    draw_lightning(surf,rect.x+6,rect.centery,enemies[0][0],enemies[0][1],
                   C2,seed=seed2+200,segs=8,jitter=5,branches=2)

    # Corona at each enemy: electric halos + sparks
    for ei2,(ex2,ey2) in enumerate(enemies):
        radial_glow(surf,ex2,ey2,14,C,int(60+40*math.sin(t*8+ei2)),1.8)
        for sp2 in range(10):
            sr2 = rng(seed2*3+sp2*7+ei2*13)
            sa2 = sr2.uniform(0,math.pi*2)
            sd = sr2.uniform(5,18)
            sx2 = int(ex2+math.cos(sa2)*sd)
            sy2 = int(ey2+math.sin(sa2)*sd)
            sa3 = sr2.randint(80,220)
            ss2 = pygame.Surface((4,4),pygame.SRCALPHA)
            sc2 = sr2.choice([C,C2,C4])
            pygame.draw.circle(ss2,(*sc2,sa3),(2,2),1)
            surf.blit(ss2,(sx2-2,sy2-2))

# ── 38. Gatling Turret ───────────────────────────────────────────────────────
def anim_gatling_turret(surf, rect, t):
    C  = (215, 195, 145)
    C2 = (255, 230, 180)
    C3 = (140, 120, 80)
    C4 = (255, 160, 40)  # hot barrel glow

    tx2 = rect.x + 22
    ty3 = rect.centery

    # Barrel spin speed (4 barrels)
    spin = t * 840  # degrees — very fast
    barrel_r = 10
    n_barrels = 4

    # Turret base/body
    base_s = pygame.Surface((28,24),pygame.SRCALPHA)
    pygame.draw.rect(base_s,(*C3,220),(2,8,24,14))
    pygame.draw.rect(base_s,(*C3,200),(0,10,4,10))
    # Ammo feed
    pygame.draw.rect(base_s,(100,90,70,180),(4,16,12,6))
    # Center hub
    pygame.draw.circle(base_s,(*C,220),(14,13),5)
    pygame.draw.circle(base_s,(*C2,180),(14,13),3)

    # Spinning barrels
    for bi in range(n_barrels):
        ba = math.radians(spin + bi*90)
        # Barrel muzzle pos
        mx2 = int(14 + barrel_r*math.cos(ba))
        my2 = int(13 + barrel_r*math.sin(ba))
        # Barrel line
        bx1 = int(14+3*math.cos(ba))
        by1 = int(13+3*math.sin(ba))
        pygame.draw.line(base_s,(*C3,220),(bx1,by1),(mx2,my2),3)
        # Muzzle end
        pygame.draw.circle(base_s,(*C,220),(mx2,my2),3)
        # Hot barrel glow on front barrel (closest to firing direction)
        if math.cos(ba) > 0.6:  # barrel pointing right
            pygame.draw.circle(base_s,(*C4,int(150*math.cos(ba))),(mx2,my2),4)

    surf.blit(base_s,(tx2-14,ty3-13))

    # Rapid fire rounds (8 at a time)
    for ri2 in range(8):
        rf = frac(t*5+ri2*0.125, 1.0)
        if rf > 0.7: continue
        rx = int(tx2+22 + rf*(rect.w-52))
        # Spread: tiny horizontal variation
        ry = ty3 + int(rng(ri2*7+int(t*60)).randint(-5,5))
        # Tracer round (every 3rd is a bright tracer)
        is_tracer = (ri2 % 3 == 0)
        rc2 = C4 if is_tracer else C
        ra2 = int((200 if is_tracer else 120)*(1-rf*0.3))

        # Tracer trail
        if is_tracer:
            tr_len = int(rf*rect.w*0.15)
            for tr2 in range(tr_len):
                tf2 = tr2/tr_len
                trx = rx-tr_len+tr2
                try2 = ry
                ts2 = pygame.Surface((4,4),pygame.SRCALPHA)
                pygame.draw.line(ts2,(*C4,int(100*tf2)),(0,2),(3,2),1)
                surf.blit(ts2,(trx,try2-2))

        # Terminal impact sparks when rounds hit
        if rf > 0.78:
            spark_a = (rf - 0.78) / 0.22
            draw_spark_shower(surf, rx + 6, ry, C4, n=6, max_len=7,
                              seed=ri2 * 11 + int(t * 35), alpha=spark_a * 0.7)

        if rf > 0.78:
            spark_a = (rf - 0.78) / 0.22
            draw_spark_shower(surf, rx + 6, ry, C4, n=6, max_len=7,
                              seed=ri2 * 11 + int(t * 35), alpha=spark_a * 0.7)
        rs2 = pygame.Surface((10,5),pygame.SRCALPHA)
        pygame.draw.ellipse(rs2,(*rc2,ra2),(0,1,10,3))
        if is_tracer:
            pygame.draw.ellipse(rs2,(255,255,220,ra2//2),(3,1,5,3))
        surf.blit(rs2,(rx-5,ry-2))

    # Barrel heat glow
    for bi2 in range(n_barrels):
        ba2 = math.radians(spin+bi2*90)
        if math.cos(ba2) > 0.5:
            mx2 = tx2 + int(barrel_r*math.cos(ba2))
            my2 = ty3 + int(barrel_r*math.sin(ba2))
            radial_glow(surf,mx2,my2,6,C4,int(80*math.cos(ba2)),1.5)

    # Brass casings ejecting downward
    for ei2 in range(3):
        ef2 = frac(t*4+ei2*0.33,1.0)
        if ef2 > 0.5:
            ecx = int(tx2+14+ef2*10)
            ecy = int(ty3+8+ef2*14)
            ecs = pygame.Surface((8,5),pygame.SRCALPHA)
            pygame.draw.ellipse(ecs,(200,160,60,int(220*(1-ef2*2) if ef2 < 0.5 else 0)),(0,1,8,3))
            surf.blit(ecs,(ecx,ecy))

# ── 39. Asteroid Drill ───────────────────────────────────────────────────────
def anim_asteroid_drill(surf, rect, t):
    C  = (195, 175, 135)
    C2 = (255, 180, 80)  # laser/drill
    C3 = (140, 125, 100)
    C4 = (255, 220, 150)
    # Mining laser burning through spinning asteroid

    ax = rect.right - 28
    ay = rect.centery

    # Mining laser beam — pulsing, hot
    pulse = 0.8 + 0.2*math.sin(t*10)
    draw_beam(surf,
              rect.x+6, rect.centery,
              ax, ay,
              C2, core_w=2, glow_w=10, glow_a=int(60*pulse), core_a=int(200*pulse), flicker_t=t)

    # Spinning asteroid — detailed irregular polygon
    spin2 = t*1.8
    n_pts = 10
    asteroid_pts_local = []
    for i in range(n_pts):
        base_ang = math.radians(i*36+spin2*57.3)
        # Irregular radius (seeded per vertex)
        r2 = 12+4*math.sin(i*2.7)+3*math.cos(i*1.3)
        asteroid_pts_local.append((
            ax + int(r2*math.cos(base_ang)),
            ay + int(r2*math.sin(base_ang))
        ))

    if len(asteroid_pts_local) >= 3:
        # Shadow side
        ast_s = pygame.Surface((rect.w,rect.h),pygame.SRCALPHA)
        local_pts = [(p[0]-rect.x,p[1]-rect.y) for p in asteroid_pts_local]
        pygame.draw.polygon(ast_s,(*C3,240),local_pts)
        # Lit side (craters, highlights)
        lit_pts = local_pts[:len(local_pts)//2+2]
        if len(lit_pts) >= 3:
            pygame.draw.polygon(ast_s,(*C,200),lit_pts)
        pygame.draw.polygon(ast_s,(*C3,120),local_pts,2)
        # Craters
        for ci2 in range(3):
            cr2 = rng(ci2*11)
            crater_ang = math.radians(ci2*120+spin2*30)
            cx2 = ax+int(6*math.cos(crater_ang))-rect.x
            cy2 = ay+int(6*math.sin(crater_ang))-rect.y
            cr2_r = cr2.randint(2,4)
            pygame.draw.circle(ast_s,(*C3,200),(cx2,cy2),cr2_r)
            pygame.draw.circle(ast_s,(80,70,60,180),(cx2,cy2),cr2_r,1)
        surf.blit(ast_s,(rect.x,rect.y))

    # Drill impact point — molten contact
    contact_x = ax - 12  # laser hits surface
    contact_y = ay
    radial_glow(surf,contact_x,contact_y,10,C2,int(150*pulse),1.6)

    # Ejected debris — flying off in all directions
    for di2 in range(10):
        dr2 = rng(int(t*8)+di2*7)
        da2 = dr2.uniform(math.pi*1.2, math.pi*2.2)  # mostly away from laser
        dd = dr2.uniform(8,28)
        dpx = int(contact_x+math.cos(da2)*dd)
        dpy = int(contact_y+math.sin(da2)*dd)
        dsize = dr2.randint(2,5)
        da3 = int(dr2.uniform(80,200))
        dc2 = col_lerp(C3,C4,dr2.random())
        ds2 = pygame.Surface((dsize*2+2,dsize*2+2),pygame.SRCALPHA)
        # Rock shard shape
        shard_pts = [(dsize+1,0),(dsize*2+1,dsize+1),(dsize+1,dsize*2+1),(0,dsize+1)]
        pygame.draw.polygon(ds2,(*dc2,da3),shard_pts)
        surf.blit(ds2,(dpx-dsize-1,dpy-dsize-1))

    # Laser source glow
    radial_glow(surf,rect.x+6,rect.centery,12,C2,int(100+50*math.sin(t*8)),1.8)

    # Mineral extraction particles — rare glittery drops
    for mi2 in range(4):
        mf = frac(t*0.8+mi2*0.25, 1.0)
        mx2 = int(contact_x + mf*40)
        my2 = int(contact_y - mf*20 + mf*mf*30)
        ma = int(200*math.sin(mf*math.pi))
        ms = pygame.Surface((7,7),pygame.SRCALPHA)
        pygame.draw.polygon(ms,(200,240,255,ma),[(3,0),(6,3),(3,6),(0,3)])
        surf.blit(ms,(mx2-3,my2-3))



# ── 40. Solar Cannon ─────────────────────────────────────────────────────────
def anim_solar_cannon(surf, rect, t):
    C  = (255, 200, 60)
    C2 = (255, 255, 160)
    C3 = (255, 120, 0)
    C4 = (255, 255, 220)
    period = 2.6

    f = frac(t, period)
    cx_charge = rect.x + 20
    cy_charge = rect.centery

    if f < 0.50:
        # CHARGE — solar plasma vortex building up
        cf = eout(f / 0.50)

        # Corona loops — arcing plasma filaments
        n_loops = int(4 + cf * 8)
        loop_seed = int(t * 6)
        for li in range(n_loops):
            lr2 = rng(loop_seed + li * 31)
            loop_ang = math.radians(lr2.uniform(0, 360) + t * 40)
            loop_r   = lerp(6, 30, cf) + lr2.uniform(-4, 4)
            loop_pts = []
            for lp in range(12):
                lpf  = lp / 11
                la   = loop_ang + math.radians(lpf * 200 - 100)
                lr_  = loop_r * math.sin(lpf * math.pi) * (0.6 + 0.4 * lr2.random())
                lx   = cx_charge + int(math.cos(la) * lr_ * 1.2)
                ly   = cy_charge + int(math.sin(la) * lr_ * 0.7)
                loop_pts.append((lx, ly))
            if len(loop_pts) >= 2:
                ls = pygame.Surface((rect.w, rect.h), pygame.SRCALPHA)
                rel = [(p[0]-rect.x, p[1]-rect.y) for p in loop_pts]
                pygame.draw.lines(ls, (*C3, int(120*cf)), False, rel, 2)
                pygame.draw.lines(ls, (*C,  int(60*cf)),  False, rel, 1)
                surf.blit(ls, (rect.x, rect.y))

        # Solar granulation — convective cells on the sphere
        gran_r = int(lerp(4, 24, cf))
        for gi in range(int(cf * 20)):
            gr2   = rng(gi * 17 + int(t * 4))
            g_ang = gr2.uniform(0, math.pi * 2)
            g_r   = gr2.uniform(0, gran_r * 0.9)
            gx    = cx_charge + int(math.cos(g_ang) * g_r)
            gy    = cy_charge + int(math.sin(g_ang) * g_r * 0.85)
            g_sz  = max(1, int(gr2.uniform(2, 5) * cf))
            g_a   = int(gr2.uniform(100, 220) * cf)
            gc    = col_lerp(C3, C2, gr2.random())
            gs    = pygame.Surface((g_sz*2+2, g_sz*2+2), pygame.SRCALPHA)
            pygame.draw.circle(gs, (*gc, g_a), (g_sz+1, g_sz+1), g_sz)
            surf.blit(gs, (gx-g_sz-1, gy-g_sz-1))

        # Particle convergence spiral
        n_part = int(8 + cf * 32)
        for pi2 in range(n_part):
            spiral_t2 = t * 3 + pi2 * math.pi * 2 / n_part
            in_r = lerp(48, 2, eout(cf)) * (0.7 + 0.3 * math.sin(spiral_t2 * 1.5))
            in_ang2 = spiral_t2
            px_ = cx_charge + int(math.cos(in_ang2) * in_r)
            py_ = cy_charge + int(math.sin(in_ang2) * in_r * 0.75)
            pr_ = max(1, int(3 * cf))
            pa_ = int(200 * cf)
            pc_ = col_lerp(C, C2, cf * (1 - abs(math.cos(in_ang2))))
            ps_ = pygame.Surface((pr_*2+2, pr_*2+2), pygame.SRCALPHA)
            pygame.draw.circle(ps_, (*pc_, pa_), (pr_+1, pr_+1), pr_)
            surf.blit(ps_, (px_-pr_-1, py_-pr_-1))

        # Central solar orb with limb darkening
        orb_r = int(lerp(3, gran_r, cf))
        if orb_r > 2:
            for ri2 in range(orb_r, 0, -2):
                ratio2 = ri2 / orb_r
                limb   = 1.0 - (1.0 - ratio2) ** 2 * 0.6   # limb darkening
                oc2    = col_lerp(C3, C2, ratio2)
                oc2    = (int(oc2[0]*limb), int(oc2[1]*limb), int(oc2[2]*limb))
                a_orb  = int(220 * cf)
                pygame.draw.circle(surf, (*oc2, a_orb), (cx_charge, cy_charge), ri2)
        radial_glow2(surf, cx_charge, cy_charge, orb_r+12, C2, C3, int(180*cf), 1.2)

    elif f < 0.62:
        # FIRE — concentrated solar beam
        ff = (f - 0.50) / 0.12
        # White-hot origin flash
        radial_glow2(surf, cx_charge, cy_charge, int(40*(1-ff)), C4, C3, int(255*(1-ff)), 0.9)
        # Beam narrows from wide to tight as ff increases
        beam_gw = int(lerp(40, 14, ff))
        beam_cw = int(lerp(10, 3, ff))
        beam_a  = int(255 * (1 - ff * 0.3))
        draw_beam(surf, cx_charge, cy_charge, rect.right, cy_charge,
                  C, core_w=beam_cw, glow_w=beam_gw, glow_a=beam_a//3,
                  core_a=beam_a, flicker_t=t)
        # White core of extreme heat
        draw_beam(surf, cx_charge, cy_charge, rect.right, cy_charge,
                  C4, core_w=max(1,beam_cw//2), glow_w=4, glow_a=beam_a//4,
                  core_a=int(beam_a*0.8), flicker_t=t*1.4)
        # Solar prominences erupting along beam
        for pi3 in range(6):
            pf2 = frac(t * 3 + pi3 * 0.16, 1.0)
            px_ = int(cx_charge + pf2 * rect.w * 0.85)
            pr2 = pygame.Surface((rect.w, rect.h), pygame.SRCALPHA)
            prom_h = int(18 * math.sin(pf2 * math.pi))
            pygame.draw.line(pr2, (*C, int(80*(1-ff))),
                (px_-rect.x, cy_charge-rect.y),
                (px_-rect.x, cy_charge-rect.y - prom_h), 2)
            pygame.draw.line(pr2, (*C3, int(40*(1-ff))),
                (px_-rect.x, cy_charge-rect.y),
                (px_-rect.x, cy_charge-rect.y + prom_h//2), 2)
            surf.blit(pr2, (rect.x, rect.y))
        # Impact corona
        if ff > 0.4:
            draw_impact_burst(surf, rect.right-4, cy_charge, C2,
                              n=60, max_dist=32, seed=40, alpha=(ff-0.4)/0.6)
            draw_spark_shower(surf, rect.right-4, cy_charge, C4,
                              n=25, max_len=26, seed=41, alpha=(ff-0.4)/0.6)
        radial_glow2(surf, rect.right-4, cy_charge, int(38*(1-ff*0.5)),
                     C4, C3, int(220*(1-ff)), 1.1)
    else:
        # COOLDOWN — glowing hot barrel rings
        cf2 = (f - 0.62) / 0.38
        radial_glow2(surf, cx_charge, cy_charge, int(20*(1-cf2)), C3, C, int(140*(1-cf2)), 1.6)

# ── 41. Quantum Shredder ─────────────────────────────────────────────────────
def anim_quantum_shredder(surf, rect, t):
    C  = (180, 80, 255)
    C2 = (240, 160, 255)
    C3 = (80,  20, 180)
    C4 = (255, 220, 255)
    period = 1.0

    f = frac(t, period)

    # Background: reality fracturing — thin horizontal scan lines with glitch
    scan_seed = int(t * 20)
    for si in range(8):
        sr2 = rng(scan_seed + si * 7)
        sx2 = rect.x + sr2.randint(0, rect.w - 30)
        sy2 = rect.y + sr2.randint(0, rect.h - 3)
        sw2 = sr2.randint(10, 40)
        sa2 = sr2.randint(15, 60)
        sc2 = sr2.choice([C, C2, C3, C4, (255,255,255)])
        ss2 = pygame.Surface((sw2, 2), pygame.SRCALPHA)
        ss2.fill((*sc2, sa2))
        surf.blit(ss2, (sx2, sy2))

    x = int(rect.x + f * rect.w)
    y = rect.centery

    # Quantum superposition: 3 overlapping ghost copies at offset positions
    for ghost in range(3):
        ghost_phase = f + ghost * 0.08
        ghost_x = int(rect.x + ghost_phase * rect.w) % (rect.w) + rect.x
        ghost_y = rect.centery + int(math.sin(ghost_phase * math.pi * 4 + ghost * 2) * 14)
        ga = int(80 - ghost * 20)
        if ga < 5: continue
        gc = [C, C2, C3][ghost]
        gs = pygame.Surface((20, 20), pygame.SRCALPHA)
        pygame.draw.circle(gs, (*gc, ga), (10, 10), 8)
        pygame.draw.circle(gs, (*gc, ga//2), (10, 10), 8, 1)
        surf.blit(gs, (ghost_x - 10, ghost_y - 10))

    # Quantum trail — chromatic aberration ribbons
    for tr in range(16):
        tf = tr / 16
        tx2 = x - int(tf * 32)
        # RGB split — red shifts right, blue shifts left
        for ch, off in enumerate([-2, 0, 2]):
            cc = [(255,0,0), C, (0,100,255)][ch]
            ta = int(90 * (1-tf) * (1 - f*0.2))
            ts2 = pygame.Surface((6, 6), pygame.SRCALPHA)
            pygame.draw.circle(ts2, (*cc, ta//3), (3, 3), 3)
            surf.blit(ts2, (tx2 - 3 + off, y - 3))

    # Core projectile: fractal quantum orb — rotating geometry
    rot  = t * 7
    orb_s = pygame.Surface((28, 28), pygame.SRCALPHA)
    oc_  = 14
    # Outer geometry (octagon, rotating)
    oct_pts = [(oc_+int(11*math.cos(math.radians(i*45+rot*57.3))),
                oc_+int(11*math.sin(math.radians(i*45+rot*57.3)))) for i in range(8)]
    pygame.draw.polygon(orb_s, (*C3, 160), oct_pts)
    pygame.draw.polygon(orb_s, (*C,  200), oct_pts, 2)
    # Mid triangle (counter-rotating)
    tri_pts = [(oc_+int(8*math.cos(math.radians(i*120-rot*57.3*1.5))),
                oc_+int(8*math.sin(math.radians(i*120-rot*57.3*1.5)))) for i in range(3)]
    pygame.draw.polygon(orb_s, (*C2, 180), tri_pts, 2)
    # Glowing core
    pygame.draw.circle(orb_s, (*C4, 240), (oc_, oc_), 4)
    pygame.draw.circle(orb_s, (255, 255, 255, 220), (oc_-1, oc_-1), 2)
    # Quantum uncertainty sparks
    for qi in range(8):
        qa  = math.radians(qi * 45 + rot * 90)
        qr_ = 10 + 3 * math.sin(t * 5 + qi)
        qx  = oc_ + int(math.cos(qa) * qr_)
        qy  = oc_ + int(math.sin(qa) * qr_)
        if 0 <= qx < 28 and 0 <= qy < 28:
            orb_s.set_at((qx, qy), (*C2, int(180 * abs(math.sin(t * 6 + qi)))))
    surf.blit(orb_s, (x - 14, y - 14))
    radial_glow2(surf, x, y, 22, C4, C3, 120, 2.0)

    # Dimensional shatter on impact
    if f > 0.82:
        hf = (f - 0.82) / 0.18
        ex2 = rect.right - 6
        ey2 = rect.centery
        draw_ring_burst(surf, ex2, ey2, C, rings=4, max_r=30, progress=hf, alpha=180, seed=41)
        draw_impact_burst(surf, ex2, ey2, C2, n=55, max_dist=28, seed=41, alpha=hf)
        draw_spark_shower(surf, ex2, ey2, C4, n=22, max_len=20, seed=42, alpha=hf * 0.8)
        # Quantum collapse dark flash
        if hf < 0.3:
            qs = pygame.Surface((rect.w, rect.h), pygame.SRCALPHA)
            qs.fill((*C3, int(40 * (1 - hf / 0.3))))
            surf.blit(qs, (rect.x, rect.y))

# ── 42. Crystal Spike ────────────────────────────────────────────────────────
def anim_crystal_spike(surf, rect, t):
    C  = (200, 245, 255)
    C2 = (255, 255, 255)
    C3 = (100, 200, 230)
    C4 = (160, 230, 255)
    C5 = (220, 255, 255)
    period = 1.8

    f = frac(t, period)

    if f < 0.50:
        pf = eout(f / 0.50)
        x  = int(rect.x + pf * rect.w)
        y  = rect.centery

        # Prismatic light trail — rainbow diffraction behind crystal
        for tr in range(20):
            tf = tr / 20
            tx_ = x - int(tf * 36)
            # Prismatic rainbow smear
            hue_angle = tf * math.pi * 2 + t * 2
            rc2 = (int(128 + 127 * math.cos(hue_angle)),
                   int(128 + 127 * math.cos(hue_angle + 2.09)),
                   int(128 + 127 * math.cos(hue_angle + 4.18)))
            ta  = int(110 * (1 - tf) * pf)
            ts2 = pygame.Surface((5, 3), pygame.SRCALPHA)
            ts2.fill((*rc2, ta))
            surf.blit(ts2, (tx_ - 2, y - 1))

        # Ice shard fragments tumbling in wake
        for si in range(8):
            sr2 = rng(si * 23 + int(t * 8))
            sf  = frac(t * 1.2 + si * 0.125, 1.0)
            sx_ = x - int(sf * 28) + sr2.randint(-4, 4)
            sy_ = y + int(sr2.uniform(-12, 12) * sf)
            ss2 = pygame.Surface((8, 8), pygame.SRCALPHA)
            spt = [(4,0),(8,4),(4,8),(0,4)]
            sa2 = int(sr2.uniform(80, 180) * (1 - sf))
            pygame.draw.polygon(ss2, (*C4, sa2), spt)
            pygame.draw.polygon(ss2, (*C2, sa2 // 2), spt, 1)
            surf.blit(ss2, (sx_ - 4, sy_ - 4))

        # Crystal spike body — hexagonal prism shape
        spike_w = 32
        spike_h = 14
        spike_s = pygame.Surface((spike_w + 12, spike_h + 4), pygame.SRCALPHA)
        # Main prism body with light refraction gradient
        for xi2 in range(spike_w):
            xf2   = xi2 / spike_w
            # Refraction shimmer
            refr  = math.sin(xf2 * math.pi * 3 - t * 5) * 0.3 + 0.7
            lc    = col_lerp(C3, C5, xf2)
            lc    = (int(lc[0] * refr), int(lc[1] * refr), int(lc[2]))
            pygame.draw.line(spike_s, (*lc, 230), (xi2, 3), (xi2, spike_h + 1), 1)
        # Internal crystal planes
        for plane in range(3):
            px2 = int(6 + plane * (spike_w // 3))
            pygame.draw.line(spike_s, (*C2, 120), (px2, 3), (px2, spike_h + 1), 1)
        # Tip — sharp point
        pygame.draw.polygon(spike_s, (*C2, 250),
            [(spike_w, spike_h//2 + 2), (spike_w + 12, spike_h//2 + 2),
             (spike_w + 8, 3), (spike_w + 8, spike_h + 1)])
        # Specular highlights
        pygame.draw.line(spike_s, (255, 255, 255, 200), (4, 3), (spike_w - 4, 3), 1)
        pygame.draw.line(spike_s, (255, 255, 255, 120), (4, spike_h + 1), (spike_w - 4, spike_h + 1), 1)
        surf.blit(spike_s, (x - spike_w//2, y - spike_h//2 - 2))
        radial_glow2(surf, x, y, 16, C2, C3, 90, 2.2)

    else:
        # PRISMATIC SHATTER — crystal explodes into rainbow fragments
        sf2 = (f - 0.50) / 0.50
        ex  = rect.right - 18
        ey  = rect.centery

        # Central explosion
        draw_explosion(surf, ex, ey, sf2, 26, C3, sparks=20, seed=42)
        if sf2 < 0.22:
            draw_impact_burst(surf, ex, ey, C2, n=70, max_dist=28, seed=42, alpha=1-sf2/0.22)
            draw_impact_burst(surf, ex, ey, C5, n=40, max_dist=18, seed=43, alpha=(1-sf2/0.22)*0.6)

        # Prismatic shards flying outward
        n_shards = 12
        for shard in range(n_shards):
            sa2  = math.pi * 2 * shard / n_shards + sf2 * 0.5
            dist = int(40 * eout(sf2))
            sx2  = ex + int(math.cos(sa2) * dist)
            sy2  = ey + int(math.sin(sa2) * dist * 0.8)
            # Rainbow shard color
            hue  = shard / n_shards * math.pi * 2 + t
            rc2  = (int(128 + 127 * math.cos(hue)),
                    int(128 + 127 * math.cos(hue + 2.09)),
                    int(128 + 127 * math.cos(hue + 4.18)))
            sa3  = int(220 * (1 - sf2))
            ss2  = pygame.Surface((10, 10), pygame.SRCALPHA)
            pygame.draw.polygon(ss2, (*rc2, sa3), [(5,0),(10,5),(5,10),(0,5)])
            pygame.draw.polygon(ss2, (255,255,255,sa3//2), [(5,0),(10,5),(5,10),(0,5)], 1)
            surf.blit(ss2, (sx2 - 5, sy2 - 5))
            # Radiance from each shard
            radial_glow(surf, sx2, sy2, 8, C2, int(sa3 * 0.5), 2.5)

        # Freeze nova rings
        draw_ring_burst(surf, ex, ey, C, rings=3, max_r=36, progress=sf2, alpha=160, seed=42)

# ── 43. Meteor Strike ────────────────────────────────────────────────────────
def anim_meteor_strike(surf, rect, t):
    C  = (255, 130, 45)
    C2 = (255, 220, 100)
    C3 = (200, 80,  20)
    C4 = (255, 255, 180)
    period = 2.4

    f = frac(t, period)
    # 3 meteors in staggered waves, arcing from top-right to target
    for mi in range(3):
        mf   = frac(f * 1.4 + mi * 0.22, 1.0)
        if mf > 0.97: continue

        # Arc from top-right corner downward
        start_x = rect.right - mi * 14
        start_y = rect.y + 4
        end_x   = rect.x + int(rect.w * (0.55 + mi * 0.12))
        end_y   = rect.bottom - 10

        if mf < 0.72:
            pf  = mf / 0.72
            x_  = int(lerp(start_x, end_x, eout(pf)))
            y_  = int(lerp(start_y, end_y, ein(pf)))
            # Angle of travel for orientation
            dx_ = end_x - start_x
            dy_ = end_y - start_y
            ang = math.atan2(dy_, dx_)

            # Fire tail — elongated blaze
            for ti in range(18):
                tf  = ti / 18
                tx_ = x_ - int(math.cos(ang) * tf * 32)
                ty_ = y_ - int(math.sin(ang) * tf * 32)
                tr2 = int(8 * (1 - tf) * (0.6 + 0.4 * pf))
                ta  = int(170 * (1-tf) * pf)
                tc2 = col_lerp(C2, C, tf * 0.7)
                if tf > 0.4:
                    tc2 = col_lerp(C, (100,100,100), (tf-0.4)/0.6)
                tm  = pygame.Surface((tr2*2+2, tr2*2+2), pygame.SRCALPHA)
                pygame.draw.circle(tm, (*tc2, ta), (tr2+1, tr2+1), tr2)
                surf.blit(tm, (tx_-tr2-1, ty_-tr2-1))

            # Ablation sparks flying backward
            for ai in range(6):
                ar2   = rng(int(t*14)+mi*100+ai)
                a_ang = ang + math.pi + ar2.uniform(-0.8, 0.8)
                a_len = ar2.uniform(8, 22)
                aspx  = x_ + int(math.cos(a_ang) * a_len)
                aspy  = y_ + int(math.sin(a_ang) * a_len)
                a_s   = pygame.Surface((5, 5), pygame.SRCALPHA)
                pygame.draw.circle(a_s, (*C, int(ar2.uniform(80,180))), (2,2), 2)
                surf.blit(a_s, (aspx-2, aspy-2))

            # Meteor body — glowing rocky mass
            body_r = int(8 + 4 * pf)
            # Rocky irregular shape
            meteor_s = pygame.Surface((body_r*3, body_r*3), pygame.SRCALPHA)
            rock_pts  = []
            for ri2 in range(10):
                ra3  = math.radians(ri2 * 36 + pf * 20)
                r_r3 = body_r + rng(ri2*7+mi*3).randint(-3, 3)
                rock_pts.append((body_r + int(r_r3 * math.cos(ra3)),
                                 body_r + int(r_r3 * math.sin(ra3))))
            if len(rock_pts) >= 3:
                pygame.draw.polygon(meteor_s, (*C3, 240), rock_pts)
                # Lit face
                lit = rock_pts[:5]
                if len(lit) >= 3:
                    pygame.draw.polygon(meteor_s, (*C, 180), lit)
                # Ablation glow on leading edge
                pygame.draw.circle(meteor_s, (*C2, 200),
                    (int(body_r + math.cos(ang)*body_r*0.5),
                     int(body_r + math.sin(ang)*body_r*0.5)), body_r//2)
                pygame.draw.polygon(meteor_s, (*C3, 160), rock_pts, 2)
            surf.blit(meteor_s, (x_-body_r, y_-body_r))
            radial_glow2(surf, x_, y_, body_r+8, C2, C3, int(120*pf), 1.8)

        else:
            # IMPACT
            if2 = (mf - 0.72) / 0.28
            draw_explosion(surf, end_x, end_y, if2, 28, C, sparks=18, seed=mi*30)
            if if2 < 0.20:
                bf = 1.0 - if2 / 0.20
                draw_impact_burst(surf, end_x, end_y, C,  n=55, max_dist=28, seed=mi*30+1, alpha=bf)
                draw_spark_shower(surf, end_x, end_y, C2, n=24, max_len=22, seed=mi*30+2, alpha=bf)
                radial_glow2(surf, end_x, end_y, int(32*bf), C4, C3, int(220*bf), 1.1)
            # Crater shockwave
            if if2 > 0.1:
                draw_ring_burst(surf, end_x, end_y, C, rings=3, max_r=36,
                                progress=(if2-0.1)/0.9, alpha=140, seed=mi*30+3)

# ── 44. Plasma Web ───────────────────────────────────────────────────────────
def anim_plasma_web(surf, rect, t):
    C  = (100, 255, 200)
    C2 = (200, 255, 240)
    C3 = (40,  180, 130)
    C4 = (255, 255, 255)

    # Web anchor points — dispersed across the cell
    anchors = [
        (rect.x + 14,    rect.centery - 20),
        (rect.x + 46,    rect.centery + 18),
        (rect.x + 78,    rect.centery - 14),
        (rect.x + 108,   rect.centery + 22),
        (rect.right - 14,rect.centery - 8),
    ]

    # Draw plasma web strands connecting anchors
    seed_web = int(t * 8)
    for i in range(len(anchors)):
        for j in range(i+1, len(anchors)):
            if abs(i - j) > 2: continue
            x1, y1 = anchors[i]
            x2, y2 = anchors[j]
            # Strand flicker
            strand_s = pygame.Surface((rect.w, rect.h), pygame.SRCALPHA)
            pts = lightning_path(x1, y1, x2, y2,
                                  segs=10, jitter=4, seed=seed_web + i * 7 + j * 13)
            ipts = [(int(p[0]-rect.x), int(p[1]-rect.y)) for p in pts]
            if len(ipts) >= 2:
                pygame.draw.lines(strand_s, (*C3, 60), False, ipts, 5)
                pygame.draw.lines(strand_s, (*C,  140), False, ipts, 2)
                pygame.draw.lines(strand_s, (*C2, 220), False, ipts, 1)
            surf.blit(strand_s, (rect.x, rect.y))

    # Plasma discharge pulses traveling along strands
    pulse_f = frac(t * 1.8, 1.0)
    for i in range(len(anchors) - 1):
        x1, y1 = anchors[i]
        x2, y2 = anchors[i+1]
        px_  = int(lerp(x1, x2, pulse_f))
        py_  = int(lerp(y1, y2, pulse_f))
        radial_glow2(surf, px_, py_, 12, C4, C, 160, 1.5)
        draw_spark_shower(surf, px_, py_, C2, n=8, max_len=8,
                          seed=i + int(t * 15), alpha=0.6)

    # Anchor nodes — pulsing plasma capacitors
    for ai, (ax2, ay2) in enumerate(anchors):
        pulse = 0.75 + 0.25 * math.sin(t * 4 + ai * 1.3)
        node_r = int((6 + 3 * math.sin(t * 5 + ai * 0.8)) * pulse)
        radial_glow2(surf, ax2, ay2, node_r + 10, C2, C3, int(140 * pulse), 1.6)
        node_s = pygame.Surface((node_r*3, node_r*3), pygame.SRCALPHA)
        oc_    = node_r + node_r // 2
        pygame.draw.circle(node_s, (*C3, 200), (oc_, oc_), node_r)
        pygame.draw.circle(node_s, (*C, 230),  (oc_, oc_), int(node_r*0.7))
        pygame.draw.circle(node_s, (*C2, 240), (oc_, oc_), int(node_r*0.4))
        pygame.draw.circle(node_s, (*C4, 220), (oc_, oc_), max(1, int(node_r*0.2)))
        # Arcing micro-sparks between nodes
        for sp in range(5):
            sp_ang = math.radians(sp * 72 + t * 180 + ai * 30)
            spx_   = oc_ + int(math.cos(sp_ang) * (node_r + 4))
            spy_   = oc_ + int(math.sin(sp_ang) * (node_r + 4))
            pygame.draw.line(node_s, (*C4, 180), (oc_, oc_), (spx_, spy_), 1)
        surf.blit(node_s, (ax2 - oc_, ay2 - oc_))

    # Trapped enemy caught in web (center)
    enemy_x = int(lerp(anchors[1][0], anchors[3][0], 0.5))
    enemy_y = rect.centery
    # Enemy struggling — vibrating
    vib = int(2 * math.sin(t * 22))
    enemy_s = pygame.Surface((22, 22), pygame.SRCALPHA)
    pygame.draw.polygon(enemy_s, (80, 80, 120, 220), [(11,0),(22,11),(11,22),(0,11)])
    # Electrocution glow
    elec_a = int(120 + 80 * math.sin(t * 18))
    pygame.draw.polygon(enemy_s, (*C, elec_a), [(11,0),(22,11),(11,22),(0,11)], 2)
    surf.blit(enemy_s, (enemy_x - 11 + vib, enemy_y - 11))
    radial_glow(surf, enemy_x + vib, enemy_y, 18, C, elec_a, 1.8)

    # Web discharge sparks at enemy
    for sp2 in range(10):
        sr2_ = rng(int(t*12)+sp2*7)
        s_ang = sr2_.uniform(0, math.pi*2)
        sd_   = sr2_.uniform(5, 20)
        spx2  = enemy_x + int(math.cos(s_ang)*sd_)
        spy2  = enemy_y + int(math.sin(s_ang)*sd_)
        ss_   = pygame.Surface((4,4),pygame.SRCALPHA)
        pygame.draw.circle(ss_, (*C4, sr2_.randint(80,220)), (2,2), 1)
        surf.blit(ss_, (spx2-2, spy2-2))

# ── 45. Void Singularity ─────────────────────────────────────────────────────
def anim_void_singularity(surf, rect, t):
    C  = (120, 40, 200)
    C2 = (200, 120, 255)
    C3 = (30,  0,  80)
    C4 = (240, 200, 255)
    period = 3.0

    f = frac(t, period)
    cx2 = rect.x + int(rect.w * 0.62)
    cy2 = rect.centery

    if f < 0.35:
        # PROJECTILE — dark void orb hurtling forward
        pf = eout(f / 0.35)
        x_ = int(rect.x + pf * rect.w * 0.62)
        y_ = rect.centery

        # Space distortion trail — nearby pixels warped into void
        for tr in range(12):
            tf = tr / 12
            tx2_ = x_ - int(tf * 30)
            # Dark smear with purple edge
            ts2  = pygame.Surface((10, 20), pygame.SRCALPHA)
            ts2.fill((*C3, int(100 * (1-tf))))
            pygame.draw.rect(ts2, (*C, int(40 * (1-tf))), (0, 0, 10, 20), 1)
            surf.blit(ts2, (tx2_ - 5, y_ - 10))

        # Void orb: black center, purple corona, gravitational lens ring
        radial_glow2(surf, x_, y_, 24, C2, C3, 140, 1.4)
        orb_s2 = pygame.Surface((28, 28), pygame.SRCALPHA)
        # Hawking radiation ring
        for ri2 in range(16):
            ra2  = math.radians(ri2 * 22.5 + t * 60)
            rr2  = 12 + 2 * math.sin(t * 4 + ri2)
            rx2  = 14 + int(math.cos(ra2) * rr2)
            ry2  = 14 + int(math.sin(ra2) * rr2)
            rc2  = col_lerp(C2, C4, math.sin(t * 3 + ri2) * 0.5 + 0.5)
            ra3  = int(100 + 60 * math.sin(t * 5 + ri2))
            pygame.draw.circle(orb_s2, (*rc2, ra3), (rx2, ry2), 1)
        # Event horizon
        pygame.draw.circle(orb_s2, (*C, 200), (14, 14), 9)
        pygame.draw.circle(orb_s2, (0, 0, 0, 255), (14, 14), 7)
        pygame.draw.circle(orb_s2, (*C, 80), (14, 14), 7, 2)
        # Void interior stars (micro-dots from another dimension)
        for si3 in range(8):
            sx3 = 14 + rng(si3*11+int(t*3)).randint(-5, 5)
            sy3 = 14 + rng(si3*13+int(t*3)).randint(-5, 5)
            if (sx3-14)**2 + (sy3-14)**2 < 36:
                orb_s2.set_at((sx3, sy3), (200, 200, 255, 180))
        surf.blit(orb_s2, (x_ - 14, y_ - 14))

    else:
        # SINGULARITY — massive gravitational collapse then explosion
        ef = (f - 0.35) / 0.65
        implosion_f = clamp(ef * 2.5, 0, 1)
        explosion_f = clamp((ef - 0.4) / 0.6, 0, 1)

        # IMPLOSION PHASE — everything gets sucked inward
        if implosion_f > 0 and explosion_f < 0.05:
            imp_r = int(lerp(50, 6, eout(implosion_f)))
            # Inward-rushing debris
            for di3 in range(24):
                da3  = math.pi * 2 * di3 / 24
                dist = imp_r + rng(di3*7+int(t*20)).randint(-4, 4)
                dx3  = cx2 + int(math.cos(da3) * dist)
                dy3  = cy2 + int(math.sin(da3) * dist)
                ds3  = pygame.Surface((5, 5), pygame.SRCALPHA)
                dc3  = col_lerp(C2, C4, di3/24)
                da_  = int(200 * (1 - implosion_f))
                pygame.draw.circle(ds3, (*dc3, da_), (2, 2), 2)
                surf.blit(ds3, (dx3-2, dy3-2))
            # Shrinking event horizon
            radial_glow2(surf, cx2, cy2, imp_r + 12, C2, C3, int(200 * (1-implosion_f)), 1.3)
            radial_glow(surf,  cx2, cy2, imp_r, C, int(180 * (1-implosion_f)), 1.8)
            # Black hole at center
            if imp_r > 3:
                pygame.draw.circle(surf, (0, 0, 0), (cx2, cy2), imp_r)
                pygame.draw.circle(surf, (*C, 120), (cx2, cy2), imp_r, 3)

        # EXPLOSION PHASE — void collapses and annihilates outward
        if explosion_f > 0:
            draw_explosion(surf, cx2, cy2, explosion_f, 44, C, sparks=30, seed=45)
            if explosion_f < 0.22:
                bf = 1.0 - explosion_f / 0.22
                draw_impact_burst(surf, cx2, cy2, C2, n=90, max_dist=48, seed=45, alpha=bf)
                draw_impact_burst(surf, cx2, cy2, C4, n=50, max_dist=28, seed=46, alpha=bf*0.7)
                draw_spark_shower(surf, cx2, cy2, C4, n=40, max_len=40, seed=47, alpha=bf)
                radial_glow2(surf, cx2, cy2, int(56*bf), C4, C3, int(255*bf), 0.9)
            draw_ring_burst(surf, cx2, cy2, C2, rings=5, max_r=55,
                            progress=explosion_f, alpha=180, seed=45)

        # Gravitational lensing — background distortion grid
        lens_a = int(40 * (1 - ef))
        if lens_a > 5:
            for lxi in range(rect.x, rect.right, 14):
                for lyi in range(rect.y, rect.bottom, 14):
                    ldx = lxi - cx2; ldy = lyi - cy2
                    ld  = max(1, math.sqrt(ldx*ldx + ldy*ldy))
                    if ld < 80:
                        bend = 6 * (1 - ld/80) * (1 - ef)
                        nx   = int(lxi + ldx/ld * (-bend))
                        ny   = int(lyi + ldy/ld * (-bend))
                        if rect.contains((nx, ny, 1, 1)):
                            ls2 = pygame.Surface((3,3), pygame.SRCALPHA)
                            pygame.draw.circle(ls2, (*C3, lens_a), (1,1), 1)
                            surf.blit(ls2, (nx-1, ny-1))

# ── 46. Magma Surge ──────────────────────────────────────────────────────────
def anim_magma_surge(surf, rect, t):
    C  = (255, 80,  20)
    C2 = (255, 200, 50)
    C3 = (180, 40,  5)
    C4 = (255, 255, 140)
    period = 2.0

    f = frac(t, period)

    if f < 0.45:
        pf = eout(f / 0.45)
        x_ = int(rect.x + pf * rect.w)
        y_ = rect.centery

        # Magma blob — organic, viscous, pulsing shape
        blob_phase = t * 5
        blob_r = 12
        blob_s = pygame.Surface((blob_r*4, blob_r*4), pygame.SRCALPHA)
        oc2    = blob_r * 2
        blob_pts = []
        for bi2 in range(20):
            ba2  = math.radians(bi2 * 18)
            # Multiple harmonics for organic blob shape
            br2  = blob_r * (0.75
                + 0.15 * math.sin(blob_phase + bi2 * 1.2)
                + 0.08 * math.sin(blob_phase * 2.3 + bi2 * 0.7)
                + 0.04 * math.sin(blob_phase * 3.7 + bi2 * 1.9))
            bx2  = oc2 + int(math.cos(ba2) * br2)
            by2  = oc2 + int(math.sin(ba2) * br2 * 1.1)
            blob_pts.append((bx2, by2))
        if len(blob_pts) >= 3:
            pygame.draw.polygon(blob_s, (*C3, 240), blob_pts)
            # Hot interior gradient
            for layer in range(4):
                lr2_  = int(blob_r * (1 - layer * 0.2))
                lc2   = col_lerp(C3, C4, layer / 3)
                la2   = int(200 - layer * 40)
                pygame.draw.circle(blob_s, (*lc2, la2), (oc2, oc2), lr2_)
            # Crust cracks — dark fissures
            for crack in range(5):
                cr2  = rng(crack * 19 + int(t * 6))
                c_ang = cr2.uniform(0, math.pi * 2)
                c_len = cr2.randint(4, blob_r)
                cx3  = oc2 + int(math.cos(c_ang) * c_len * 0.5)
                cy3  = oc2 + int(math.sin(c_ang) * c_len * 0.5)
                ex3  = oc2 + int(math.cos(c_ang) * c_len)
                ey3  = oc2 + int(math.sin(c_ang) * c_len)
                pygame.draw.line(blob_s, (*C2, 200), (cx3, cy3), (ex3, ey3), 1)
        surf.blit(blob_s, (x_ - oc2, y_ - oc2))
        radial_glow2(surf, x_, y_, blob_r + 10, C2, C3, 100, 1.8)

        # Dripping magma chunks trailing behind
        for dr2 in range(10):
            df  = dr2 / 10
            dx2 = x_ - int(df * 30)
            drip_y = y_ + int(df * 8 * math.sin(t * 4 + dr2) + df * 5)
            dsize  = int(5 * (1-df))
            da2    = int(150 * (1-df))
            if dsize < 1: continue
            dm     = pygame.Surface((dsize*2+2, dsize*2+2), pygame.SRCALPHA)
            dc3    = col_lerp(C, C3, df)
            pygame.draw.circle(dm, (*dc3, da2), (dsize+1, dsize+1), dsize)
            surf.blit(dm, (dx2-dsize-1, drip_y-dsize-1))

        # Hot gas sparks flying upward
        for si2 in range(6):
            sr2_ = rng(int(t*10)+si2)
            spx2  = x_ + sr2_.randint(-8, 8)
            spy2  = y_ - int(sr2_.uniform(0, 1) * 20 * pf) - 4
            sa3_  = int(sr2_.uniform(80, 200) * pf)
            ss2_  = pygame.Surface((5,5),pygame.SRCALPHA)
            pygame.draw.circle(ss2_, (*C2, sa3_), (2,2), 2)
            surf.blit(ss2_, (spx2-2, spy2-2))

    else:
        # MAGMA EXPLOSION — lava splash
        ef2 = (f - 0.45) / 0.55
        ex4 = rect.right - 16
        ey4 = rect.centery
        draw_explosion(surf, ex4, ey4, ef2, 34, C, sparks=22, seed=46)
        if ef2 < 0.20:
            bf2 = 1.0 - ef2 / 0.20
            draw_impact_burst(surf, ex4, ey4, C,  n=65, max_dist=32, seed=46, alpha=bf2)
            draw_spark_shower(surf, ex4, ey4, C2, n=28, max_len=26, seed=47, alpha=bf2)
            radial_glow2(surf, ex4, ey4, int(40*bf2), C4, C3, int(230*bf2), 1.0)
        # Lava splash droplets
        for li in range(10):
            la2  = math.pi * 2 * li / 10 + ef2 * 0.5
            ld2  = int(36 * eout(ef2))
            lx2  = ex4 + int(math.cos(la2) * ld2)
            # Gravity on Y
            ly2  = ey4 + int(math.sin(la2) * ld2 * 0.6 + ef2 * ld2 * 0.4)
            ls3  = pygame.Surface((8, 8), pygame.SRCALPHA)
            lc3  = col_lerp(C2, C, li/10)
            la3  = int(200 * (1-ef2))
            pygame.draw.circle(ls3, (*lc3, la3), (4,4), 3)
            # Tail
            pygame.draw.line(ls3, (*C, la3//2), (4,4),
                (int(4-math.cos(la2)*4), int(4-math.sin(la2)*4)), 1)
            surf.blit(ls3, (lx2-4, ly2-4))
        draw_ring_burst(surf, ex4, ey4, C, rings=3, max_r=44, progress=ef2, alpha=140, seed=46)

# ── 47. Arc Discharger ───────────────────────────────────────────────────────
def anim_arc_discharger(surf, rect, t):
    C  = (255, 240, 80)
    C2 = (255, 210, 20)
    C3 = (180, 150, 10)
    C4 = (255, 255, 220)
    C5 = (80,  60,  0)

    # Continuously fires forking arc bolts toward a cluster of enemies
    enemies = [
        (rect.right - 36, rect.centery - 18),
        (rect.right - 18, rect.centery + 12),
        (rect.right - 50, rect.centery + 5),
    ]

    # Draw enemies with flash damage feedback
    for ei4, (ex5, ey5) in enumerate(enemies):
        strike_f = frac(t * 4 + ei4 * 0.33, 1.0)
        flash_a  = int(100 * math.sin(strike_f * math.pi) ** 2)
        e_s      = pygame.Surface((20, 20), pygame.SRCALPHA)
        pygame.draw.polygon(e_s, (75, 75, 110, 210), [(10,0),(20,10),(10,20),(0,10)])
        if flash_a > 20:
            pygame.draw.polygon(e_s, (*C2, flash_a), [(10,0),(20,10),(10,20),(0,10)])
        surf.blit(e_s, (ex5-10, ey5-10))
        # Char marks on struck enemies
        radial_glow(surf, ex5, ey5, 10, C3, flash_a, 1.8)

    source_x = rect.x + 12
    source_y = rect.centery

    # Source capacitor — building and discharging
    cap_f    = frac(t * 2, 1.0)
    cap_r    = int(6 + 4 * eout(min(cap_f * 3, 1)))
    radial_glow2(surf, source_x, source_y, cap_r + 10, C4, C5, int(160 * cap_f), 1.5)
    cap_s    = pygame.Surface((cap_r*3, cap_r*3), pygame.SRCALPHA)
    oc3      = cap_r + cap_r // 2
    pygame.draw.circle(cap_s, (*C3, 200), (oc3, oc3), cap_r)
    pygame.draw.circle(cap_s, (*C2, 220), (oc3, oc3), int(cap_r*0.7))
    pygame.draw.circle(cap_s, (*C4, 240), (oc3, oc3), int(cap_r*0.4))
    # Charge particles orbiting
    for oi in range(8):
        oa = math.radians(oi * 45 + t * 320)
        ox_ = oc3 + int(math.cos(oa) * (cap_r + 3))
        oy_ = oc3 + int(math.sin(oa) * (cap_r + 3))
        if 0 <= ox_ < cap_r*3 and 0 <= oy_ < cap_r*3:
            cap_s.set_at((ox_, oy_), (*C4, int(200 * cap_f)))
    surf.blit(cap_s, (source_x - oc3, source_y - oc3))

    # Arc bolts — staggered, forking, with secondary arcs
    arc_seed = int(t * 25)
    for ai2, (ex5, ey5) in enumerate(enemies):
        # Each enemy arc fires at different times
        arc_phase = frac(t * 2.2 + ai2 * 0.28, 1.0)
        if arc_phase > 0.85: continue
        arc_a     = int(200 * math.sin(arc_phase * math.pi))
        if arc_a < 30: continue

        # Primary arc — thick, bright
        arc_s2 = pygame.Surface((rect.w, rect.h), pygame.SRCALPHA)
        pts2   = lightning_path(source_x, source_y, ex5, ey5,
                                segs=16, jitter=12, seed=arc_seed + ai2 * 17)
        ipts2  = [(int(p[0]-rect.x), int(p[1]-rect.y)) for p in pts2]
        if len(ipts2) >= 2:
            pygame.draw.lines(arc_s2, (*C3, arc_a//4), False, ipts2, 8)
            pygame.draw.lines(arc_s2, (*C2, arc_a//2), False, ipts2, 4)
            pygame.draw.lines(arc_s2, (*C,  arc_a),    False, ipts2, 2)
            pygame.draw.lines(arc_s2, (*C4, arc_a),    False, ipts2, 1)
        surf.blit(arc_s2, (rect.x, rect.y))

        # Branching secondary arcs from midpoints
        for fork in range(3):
            mid_i = len(pts2) // 3 * (fork + 1)
            if mid_i >= len(pts2): continue
            fx1, fy1 = pts2[mid_i]
            fork_seed = arc_seed + ai2 * 100 + fork * 13
            fork_r2   = rng(fork_seed)
            fx2_ang   = fork_r2.uniform(0, math.pi * 2)
            fx2_len   = fork_r2.uniform(12, 28)
            fx2_      = fx1 + math.cos(fx2_ang) * fx2_len
            fy2_      = fy1 + math.sin(fx2_ang) * fx2_len
            fork_pts  = lightning_path(fx1, fy1, fx2_, fy2_, segs=5, jitter=5, seed=fork_seed)
            ifork     = [(int(p[0]-rect.x), int(p[1]-rect.y)) for p in fork_pts]
            if len(ifork) >= 2:
                fork_s = pygame.Surface((rect.w, rect.h), pygame.SRCALPHA)
                pygame.draw.lines(fork_s, (*C2, arc_a//3), False, ifork, 2)
                pygame.draw.lines(fork_s, (*C4, arc_a//2), False, ifork, 1)
                surf.blit(fork_s, (rect.x, rect.y))

        # Continuous spark shower at enemy
        draw_spark_shower(surf, ex5, ey5, C4, n=10, max_len=10,
                          seed=arc_seed + ai2 * 50, alpha=arc_a / 200.0)
        draw_impact_burst(surf, ex5, ey5, C2, n=16, max_dist=12,
                          seed=arc_seed + ai2 * 50 + 5, alpha=arc_a / 200.0 * 0.6)

    # Discharge corona at source
    corona_a = int(80 + 60 * math.sin(t * 12))
    draw_spark_shower(surf, source_x, source_y, C4, n=12, max_len=10,
                      seed=arc_seed + 999, alpha=corona_a / 140.0)
    radial_glow(surf, source_x, source_y, 14, C2, corona_a, 1.6)

# ═══════════════════════════════════════════════════════════════════════════════
#  DISPATCH TABLE
# ═══════════════════════════════════════════════════════════════════════════════

ANIM_FNS = {
     1: anim_pulse_blaster,
     2: anim_heavy_cannon,
     3: anim_twin_needles,
     4: anim_soul_siphon,
     5: anim_fury_chain,
     6: anim_guardian_ray,
     7: anim_phase_bolt,
     8: anim_command_pulse,
     9: anim_siege_mortar,
    10: anim_railgun,
    11: anim_shotgun,
    12: anim_tesla_coil,
    13: anim_phase_laser,
    14: anim_missile_pod,
    15: anim_nuke,
    16: anim_cryo_caster,
    17: anim_nanite_swarm,
    18: anim_acid_pool,
    19: anim_flak_cannon,
    20: anim_plasma_caster,
    21: anim_ricochet_disc,
    22: anim_ion_disruptor,
    23: anim_gravity_bomb,
    24: anim_void_fang,
    25: anim_hellfire_lance,
    26: anim_loot_blaster,
    27: anim_holy_lance,
    28: anim_venom_spike,
    29: anim_siege_breaker,
    30: anim_glitch_shot,
    31: anim_ram_driver,
    32: anim_plasma_cutter,
    33: anim_ion_cannon,
    34: anim_cluster_bomb,
    35: anim_napalm_launcher,
    36: anim_frost_ray,
    37: anim_lightning_chain,
    38: anim_gatling_turret,
    39: anim_asteroid_drill,
    40: anim_solar_cannon,
    41: anim_quantum_shredder,
    42: anim_crystal_spike,
    43: anim_meteor_strike,
    44: anim_plasma_web,
    45: anim_void_singularity,
    46: anim_magma_surge,
    47: anim_arc_discharger,
}

# ═══════════════════════════════════════════════════════════════════════════════
#  UI — GRID
# ═══════════════════════════════════════════════════════════════════════════════

def draw_grid(surf, t, hovered):
    # Header
    pygame.draw.rect(surf,(8,10,18),(0,0,CW,HEADER_H))
    pygame.draw.line(surf,(35,50,70),(0,HEADER_H-1),(CW,HEADER_H-1),1)
    ht = fnt_hdr.render("VOID CORSAIR  ·  WEAPON ARSENAL", True, (0,200,255))
    surf.blit(ht,(20,(HEADER_H-ht.get_height())//2))
    hint = fnt_sm.render("CLICK weapon → fullscreen preview   ·   Q quit", True, (55,70,90))
    surf.blit(hint,(CW-hint.get_width()-16,(HEADER_H-hint.get_height())//2))

    for idx,(wid,name,short,wtype,color,chassis) in enumerate(WEAPONS):
        col = idx % COLS
        row = idx // COLS
        cx2 = col*CELL_W
        cy2 = HEADER_H + row*CELL_H
        cell_r = pygame.Rect(cx2,cy2,CELL_W,CELL_H)
        is_hov = (idx == hovered)
        tc2 = TYPE_CLR.get(wtype,(120,120,120))

        # Background
        bg_col = CELL_HOV if is_hov else CELL_BG
        pygame.draw.rect(surf,bg_col,cell_r)
        if is_hov:
            ts = pygame.Surface((CELL_W,CELL_H),pygame.SRCALPHA)
            ts.fill((*tc2,14))
            surf.blit(ts,cell_r.topleft)
        pygame.draw.rect(surf,BHOV if is_hov else BDIM,cell_r,1)

        # Left type accent bar
        bar_s = pygame.Surface((3,CELL_H-2),pygame.SRCALPHA)
        for ay in range(CELL_H-2):
            av = int(200*math.sin(ay/(CELL_H-2)*math.pi))
            bar_s.set_at((0,ay),(*tc2,av))
            bar_s.set_at((1,ay),(*tc2,av//2))
        surf.blit(bar_s,(cx2,cy2+1))

        # Animation preview area
        pr = pygame.Rect(cx2+4,cy2+4,CELL_W-8,PREV_H)
        pb = pygame.Surface((pr.w,pr.h),pygame.SRCALPHA)
        pb.fill((3,5,10,210))
        surf.blit(pb,pr.topleft)
        pygame.draw.rect(surf,(18,26,40),pr,1)

        fn = ANIM_FNS.get(wid)
        if fn:
            try:  fn(surf,pr,t)
            except Exception: pass

        # Name + badge
        lx = cx2+6
        ly = cy2+PREV_H+10
        ns2 = fnt_body.render(name, True, tc2 if is_hov else TW)
        surf.blit(ns2,(lx,ly))

        badge = fnt_sm.render(wtype, True, tc2)
        bw2 = badge.get_width()+6
        bh2 = badge.get_height()+3
        by2 = ly+ns2.get_height()+4
        bs2 = pygame.Surface((bw2,bh2),pygame.SRCALPHA)
        bs2.fill((*tc2,25))
        pygame.draw.rect(bs2,(*tc2,70),bs2.get_rect(),1)
        surf.blit(bs2,(lx,by2))
        surf.blit(badge,(lx+3,by2+1))

        if chassis:
            cs2 = fnt_sm.render(chassis,True,TGHOST)
            surf.blit(cs2,(lx+bw2+5,by2+1))


# ═══════════════════════════════════════════════════════════════════════════════
#  UI — FULLSCREEN PREVIEW
# ═══════════════════════════════════════════════════════════════════════════════

def draw_fullscreen(surf, idx, t):
    wid,name,short,wtype,color,chassis = WEAPONS[idx]
    tc2 = TYPE_CLR.get(wtype,(120,120,120))

    surf.fill(BG)

    # Vignette tinted to weapon type
    vig = pygame.Surface((CW,CH),pygame.SRCALPHA)
    for vx2 in range(0,CW,6):
        for vy2 in range(0,CH,6):
            dx = (vx2-CW//2)/(CW//2)
            dy = (vy2-CH//2)/(CH//2)
            dist = min(1,math.sqrt(dx*dx+dy*dy))
            vig.set_at((vx2,vy2),(*tc2,int(20*dist**2)))
    surf.blit(vig,(0,0))

    # Header
    pygame.draw.rect(surf,(8,10,20),(0,0,CW,58))
    pygame.draw.line(surf,tc2,(0,57),(CW,57),1)
    hn = fnt_title.render(name.upper(), True, tc2)
    surf.blit(hn,(36,(58-hn.get_height())//2))
    st = fnt_body.render(f"[{short}]  ·  {wtype}", True, TDIM)
    surf.blit(st,(36+hn.get_width()+18,(58-st.get_height())//2))
    if chassis:
        cs3 = fnt_body.render(f"CHASSIS: {chassis.upper()}", True, tc2)
        surf.blit(cs3,(CW-cs3.get_width()-28,16))
    hint3 = fnt_sm.render("ESC / click → grid  ·  ← → navigate", True, TGHOST)
    surf.blit(hint3,(CW-hint3.get_width()-24,38))

    # Animation panel
    am = 50
    ar = pygame.Rect(am, 72, CW-am*2, CH-72-52)
    # BG
    ab = pygame.Surface((ar.w,ar.h),pygame.SRCALPHA)
    ab.fill((3,5,10,245))
    surf.blit(ab,ar.topleft)
    # Scanlines
    for sy2 in range(0,ar.h,4):
        sl = pygame.Surface((ar.w,1),pygame.SRCALPHA)
        sl.fill((0,0,0,12))
        surf.blit(sl,(ar.x,ar.y+sy2))
    # Corner brackets
    sz = 28
    for pts3 in [
        [(ar.x,ar.y+sz),(ar.x,ar.y),(ar.x+sz,ar.y)],
        [(ar.right-sz,ar.y),(ar.right,ar.y),(ar.right,ar.y+sz)],
        [(ar.x,ar.bottom-sz),(ar.x,ar.bottom),(ar.x+sz,ar.bottom)],
        [(ar.right-sz,ar.bottom),(ar.right,ar.bottom),(ar.right,ar.bottom-sz)],
    ]:
        pygame.draw.lines(surf,tc2,False,pts3,2)
    pygame.draw.rect(surf,(22,30,44),ar,1)

    # Run animation in large central sub-rect
    sw = min(ar.w-60, 920)
    sh = min(ar.h-60, 240)
    sr3 = pygame.Rect(ar.x+(ar.w-sw)//2, ar.y+(ar.h-sh)//2, sw, sh)
    fn2 = ANIM_FNS.get(wid)
    if fn2:
        try: fn2(surf,sr3,t)
        except Exception: pass

    # Footer
    pygame.draw.rect(surf,(8,10,20),(0,CH-48,CW,48))
    pygame.draw.line(surf,(28,36,50),(0,CH-48),(CW,CH-48),1)
    pi2 = (idx-1)%len(WEAPONS)
    ni2 = (idx+1)%len(WEAPONS)
    ps3 = fnt_body.render(f"← {WEAPONS[pi2][1]}", True, TDIM)
    ns3 = fnt_body.render(f"{WEAPONS[ni2][1]} →", True, TDIM)
    is3 = fnt_body.render(f"{idx+1} / {len(WEAPONS)}", True, tc2)
    surf.blit(ps3,(36,CH-34))
    surf.blit(ns3,(CW-ns3.get_width()-36,CH-34))
    surf.blit(is3,((CW-is3.get_width())//2,CH-34))


# ═══════════════════════════════════════════════════════════════════════════════
#  MAIN
# ═══════════════════════════════════════════════════════════════════════════════

fnt_title = fnt_hdr = fnt_body = fnt_sm = None

def main():
    global fnt_title, fnt_hdr, fnt_body, fnt_sm

    pygame.init()
    screen = pygame.display.set_mode((CW,CH), pygame.SCALED|pygame.RESIZABLE)
    pygame.display.set_caption("Bit Blaster 2 — Weapon Animation Showcase")
    clock = pygame.time.Clock()

    def load_font(path, size):
        if path and os.path.exists(path):
            try: return pygame.font.Font(path, size)
            except: pass
        return pygame.font.SysFont("consolas", size)

    # Try Orbitron from local paths
    bold_path = heavy_path = None
    for d in [os.path.dirname(os.path.abspath(__file__)),
              os.path.join(os.path.dirname(os.path.abspath(__file__)),"assets","fonts")]:
        bp = os.path.join(d,"Orbitron-Bold.ttf")
        hp = os.path.join(d,"Orbitron-ExtraBold.ttf")
        if os.path.exists(bp): bold_path = bp
        if os.path.exists(hp): heavy_path = hp

    fnt_title = load_font(heavy_path, 26)
    fnt_hdr   = load_font(bold_path,  13)
    fnt_body  = load_font(bold_path,  10)
    fnt_sm    = load_font(bold_path,   8)

    hovered = -1
    fullscreen_idx = -1
    running = True

    while running:
        t = pygame.time.get_ticks() / 1000.0

        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
            elif event.type == pygame.KEYDOWN:
                if event.key == pygame.K_q: running = False
                elif event.key == pygame.K_ESCAPE:
                    if fullscreen_idx >= 0: fullscreen_idx = -1
                    else: running = False
                elif event.key == pygame.K_RIGHT and fullscreen_idx >= 0:
                    fullscreen_idx = (fullscreen_idx+1)%len(WEAPONS)
                elif event.key == pygame.K_LEFT and fullscreen_idx >= 0:
                    fullscreen_idx = (fullscreen_idx-1)%len(WEAPONS)
            elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                mx,my = event.pos
                if fullscreen_idx >= 0:
                    fullscreen_idx = -1
                elif my > HEADER_H:
                    c2 = mx//CELL_W; r2 = (my-HEADER_H)//CELL_H
                    i2 = r2*COLS+c2
                    if 0 <= i2 < len(WEAPONS): fullscreen_idx = i2
            elif event.type == pygame.MOUSEMOTION:
                mx,my = event.pos
                if fullscreen_idx < 0 and my > HEADER_H:
                    c2 = mx//CELL_W; r2 = (my-HEADER_H)//CELL_H
                    h2 = r2*COLS+c2
                    hovered = h2 if 0<=h2<len(WEAPONS) else -1
                else:
                    hovered = -1

        screen.fill(BG)
        if fullscreen_idx >= 0:
            draw_fullscreen(screen, fullscreen_idx, t)
        else:
            draw_grid(screen, t, hovered)
        pygame.display.flip()
        clock.tick(FPS)

    pygame.quit()

if __name__ == "__main__":
    main()