import pygame
import math
import random
import sys

pygame.init()

# ── Constants ──────────────────────────────────────────────────────────────
WIDTH, HEIGHT = 960, 640
TILE          = 48
FPS           = 60

# Colours
SKY       = (135, 180, 100)
DARK_GRASS= (80,  120,  50)
TRUNK     = (101,  67,  33)
LEAF      = ( 34, 139,  34)
LEAF2     = ( 50, 160,  50)
STONE_C   = (140, 140, 150)
STONE_D   = (100, 100, 110)
PLAYER_C  = ( 30, 120, 220)
SWORD_C   = (210, 210, 230)
SWORD_G   = (180, 140,  50)
HUD_BG    = (  0,   0,   0, 160)
WHITE     = (255, 255, 255)
BLACK     = (  0,   0,   0)
RED       = (220,  50,  50)
GREEN     = ( 50, 200,  80)
YELLOW    = (230, 200,  50)
CHIP_WOOD = (200, 150,  80)
CHIP_STONE= (160, 160, 170)
ORANGE    = (240, 140,  20)

screen = pygame.display.set_mode((WIDTH, HEIGHT))
pygame.display.set_caption("⚔  Mining RPG")
clock  = pygame.time.Clock()

font_big  = pygame.font.SysFont("monospace", 28, bold=True)
font_med  = pygame.font.SysFont("monospace", 18)
font_sml  = pygame.font.SysFont("monospace", 14)

# ── Camera ─────────────────────────────────────────────────────────────────
class Camera:
    def __init__(self):
        self.ox = self.oy = 0
    def update(self, tx, ty):
        self.ox = tx - WIDTH  // 2
        self.oy = ty - HEIGHT // 2
    def apply(self, x, y):
        return x - self.ox, y - self.oy

camera = Camera()

# ── Particle ───────────────────────────────────────────────────────────────
class Particle:
    def __init__(self, x, y, colour):
        self.x, self.y = x, y
        self.vx = random.uniform(-3, 3)
        self.vy = random.uniform(-5, -1)
        self.life = random.randint(20, 45)
        self.colour = colour
        self.size = random.randint(3, 7)
    def update(self):
        self.x  += self.vx
        self.y  += self.vy
        self.vy += 0.18
        self.life -= 1
    def draw(self, surf):
        sx, sy = camera.apply(self.x, self.y)
        alpha = max(0, int(255 * self.life / 45))
        s = pygame.Surface((self.size*2, self.size*2), pygame.SRCALPHA)
        pygame.draw.circle(s, (*self.colour, alpha), (self.size, self.size), self.size)
        surf.blit(s, (sx - self.size, sy - self.size))

particles = []

# ── Resource node ──────────────────────────────────────────────────────────
class Tree:
    KIND = "tree"
    def __init__(self, x, y):
        self.x, self.y = x, y
        self.max_hp = 5
        self.hp     = self.max_hp
        self.alive  = True
        # slight random scale
        self.scale  = random.uniform(0.85, 1.2)
        self.wobble = 0          # hit animation
    def hit(self, dmg):
        self.hp -= dmg
        self.wobble = 8
        chip_col = CHIP_WOOD
        for _ in range(10):
            particles.append(Particle(self.x, self.y - 40*self.scale, chip_col))
        if self.hp <= 0:
            self.alive = False
            for _ in range(20):
                particles.append(Particle(self.x, self.y - 30, CHIP_WOOD))
    def update(self):
        if self.wobble > 0:
            self.wobble -= 1
    def draw(self, surf):
        sx, sy = camera.apply(self.x, self.y)
        if not (-80 < sx < WIDTH+80 and -120 < sy < HEIGHT+40):
            return
        woff = math.sin(self.wobble * 0.9) * self.wobble * 1.2
        sc   = self.scale
        # trunk
        tw, th = int(14*sc), int(52*sc)
        pygame.draw.rect(surf, TRUNK,
                         (sx - tw//2 + int(woff), sy - th, tw, th))
        # shadow ellipse
        s = pygame.Surface((int(60*sc), 14), pygame.SRCALPHA)
        pygame.draw.ellipse(s, (0,0,0,50), s.get_rect())
        surf.blit(s, (sx - int(30*sc), sy - 6))
        # foliage circles
        for dx, dy, r, col in [
            (int(woff),          int(-th - 28*sc), int(32*sc), LEAF),
            (int(-18*sc+woff),   int(-th - 14*sc), int(22*sc), LEAF2),
            (int( 18*sc+woff),   int(-th - 14*sc), int(22*sc), LEAF),
            (int(woff),          int(-th - 50*sc), int(20*sc), LEAF2),
        ]:
            pygame.draw.circle(surf, col, (sx+dx, sy+dy), r)
        # HP bar (only if damaged)
        if self.hp < self.max_hp:
            bw = 40; bh = 6
            pygame.draw.rect(surf, RED,   (sx-bw//2, sy-int(th+70*sc), bw, bh))
            pygame.draw.rect(surf, GREEN, (sx-bw//2, sy-int(th+70*sc),
                                           int(bw*self.hp/self.max_hp), bh))

class Stone:
    KIND = "stone"
    def __init__(self, x, y):
        self.x, self.y = x, y
        self.max_hp = 8
        self.hp     = self.max_hp
        self.alive  = True
        self.size   = random.randint(28, 44)
        self.wobble = 0
    def hit(self, dmg):
        self.hp -= dmg
        self.wobble = 6
        for _ in range(12):
            particles.append(Particle(self.x, self.y - self.size//2, CHIP_STONE))
        if self.hp <= 0:
            self.alive = False
            for _ in range(25):
                particles.append(Particle(self.x, self.y - self.size//2, CHIP_STONE))
    def update(self):
        if self.wobble > 0:
            self.wobble -= 1
    def draw(self, surf):
        sx, sy = camera.apply(self.x, self.y)
        if not (-60 < sx < WIDTH+60 and -60 < sy < HEIGHT+20):
            return
        woff = math.sin(self.wobble * 1.1) * self.wobble
        r = self.size
        # shadow
        s = pygame.Surface((r*2+10, 10), pygame.SRCALPHA)
        pygame.draw.ellipse(s, (0,0,0,55), s.get_rect())
        surf.blit(s, (sx - r - 5 + int(woff), sy - 5))
        # body
        pts = []
        for i in range(8):
            a = math.pi * 2 * i / 8 - math.pi/8
            rr = r * random.uniform(0.82, 1.0)   # fixed per-frame jitter? no – use seed
            pts.append((sx + int(math.cos(a)*rr) + int(woff),
                        sy - r//2 + int(math.sin(a)*rr*0.65)))
        # re-seed to same shape every frame
        rng = random.Random(id(self))
        pts = []
        for i in range(8):
            a   = math.pi * 2 * i / 8 - math.pi/8
            rr  = r * (0.82 + rng.random() * 0.18)
            pts.append((sx + int(math.cos(a)*rr) + int(woff),
                        sy - r//3 + int(math.sin(a)*rr*0.6)))
        pygame.draw.polygon(surf, STONE_C, pts)
        pygame.draw.polygon(surf, STONE_D, pts, 2)
        # highlight
        pygame.draw.circle(surf, (200,200,210),
                           (sx - r//4 + int(woff), sy - r//2 + 4), r//5)
        if self.hp < self.max_hp:
            bw = 44; bh = 6
            pygame.draw.rect(surf, RED,   (sx-bw//2, sy-r-18, bw, bh))
            pygame.draw.rect(surf, GREEN, (sx-bw//2, sy-r-18,
                                           int(bw*self.hp/self.max_hp), bh))

# ── World generation ────────────────────────────────────────────────────────
WORLD_W, WORLD_H = 3200, 2400

def gen_world():
    objs = []
    placed = []
    def ok(x, y, min_d=90):
        for px, py in placed:
            if math.hypot(x-px, y-py) < min_d:
                return False
        return True

    for _ in range(60):
        for attempt in range(40):
            x = random.randint(80, WORLD_W-80)
            y = random.randint(80, WORLD_H-80)
            if ok(x, y):
                objs.append(Tree(x, y))
                placed.append((x, y))
                break
    for _ in range(50):
        for attempt in range(40):
            x = random.randint(80, WORLD_W-80)
            y = random.randint(80, WORLD_H-80)
            if ok(x, y, 70):
                objs.append(Stone(x, y))
                placed.append((x, y))
                break
    return objs

world_objects = gen_world()

# background tile grid (grass tufts for variety)
grass_tufts = [(random.randint(0, WORLD_W), random.randint(0, WORLD_H),
                random.randint(4,10), random.randint(0,255))
               for _ in range(1800)]

# ── Player ─────────────────────────────────────────────────────────────────
class Player:
    SPEED  = 3.5
    REACH  = 80       # swing range

    def __init__(self):
        self.x = WORLD_W // 2
        self.y = WORLD_H // 2
        self.dx = self.dy = 0.0
        self.facing     = 0.0        # angle in radians (right = 0)
        # swing state
        self.swinging   = False
        self.swing_t    = 0          # timer 0-1
        self.swing_dur  = 18         # frames
        self.swing_base = 0.0        # angle swing started from
        # inventory
        self.wood  = 0
        self.stone = 0
        # hp
        self.hp = 100
        self.max_hp = 100

    # ── movement ──
    def handle_input(self):
        keys = pygame.key.get_pressed()
        self.dx = self.dy = 0.0
        if keys[pygame.K_a] or keys[pygame.K_LEFT]:  self.dx -= 1
        if keys[pygame.K_d] or keys[pygame.K_RIGHT]: self.dx += 1
        if keys[pygame.K_w] or keys[pygame.K_UP]:    self.dy -= 1
        if keys[pygame.K_s] or keys[pygame.K_DOWN]:  self.dy += 1
        if self.dx or self.dy:
            l = math.hypot(self.dx, self.dy)
            self.dx /= l; self.dy /= l
            self.facing = math.atan2(self.dy, self.dx)

    def update(self):
        self.handle_input()
        nx = self.x + self.dx * self.SPEED
        ny = self.y + self.dy * self.SPEED
        nx = max(20, min(WORLD_W-20, nx))
        ny = max(20, min(WORLD_H-20, ny))
        self.x, self.y = nx, ny
        if self.swinging:
            self.swing_t += 1
            if self.swing_t >= self.swing_dur:
                self.swinging = False
                self.swing_t  = 0

    def start_swing(self):
        if not self.swinging:
            self.swinging   = True
            self.swing_t    = 0
            self.swing_base = self.facing

    # ── sword arc geometry ──
    def sword_arc_angle(self):
        """Return current tip angle of the sword arc."""
        if not self.swinging:
            return self.facing
        # half-circle sweep: from facing-90° to facing+90°
        t = self.swing_t / self.swing_dur          # 0 → 1
        ease = math.sin(t * math.pi)               # bell curve speed
        progress = t                               # linear sweep
        sweep = math.pi                            # 180 degrees
        return self.swing_base - sweep/2 + sweep * progress

    def check_hits(self, objs):
        if not self.swinging:
            return
        # only deal damage once per swing, near mid-arc
        if self.swing_t != self.swing_dur // 2:
            return
        base_a = self.swing_base
        arc_half = math.pi / 2                    # ±90° from facing
        for obj in objs:
            if not obj.alive:
                continue
            dx = obj.x - self.x
            dy = obj.y - self.y
            dist = math.hypot(dx, dy)
            if dist > self.REACH + 30:
                continue
            ang = math.atan2(dy, dx)
            diff = abs(math.atan2(math.sin(ang - base_a),
                                  math.cos(ang - base_a)))
            if diff < arc_half:
                obj.hit(1)
                if obj.KIND == "tree"  and not obj.alive: self.wood  += 1
                if obj.KIND == "stone" and not obj.alive: self.stone += 1

    def draw(self, surf):
        sx, sy = camera.apply(self.x, self.y)

        # shadow
        s = pygame.Surface((36,10), pygame.SRCALPHA)
        pygame.draw.ellipse(s, (0,0,0,70), s.get_rect())
        surf.blit(s, (sx-18, sy-4))

        # body
        pygame.draw.circle(surf, PLAYER_C, (sx, sy-16), 14)   # head
        pygame.draw.rect  (surf, PLAYER_C, (sx-10, sy-4, 20, 22))  # torso
        # legs
        for lx in (-5, 5):
            pygame.draw.rect(surf, (20,80,160), (sx+lx-3, sy+18, 6, 14))
        # arms
        pygame.draw.rect(surf, PLAYER_C, (sx-16, sy-2, 6, 16))
        pygame.draw.rect(surf, PLAYER_C, (sx+10, sy-2, 6, 16))
        # eyes
        ex = sx + int(math.cos(self.facing)*6)
        ey = (sy-16) + int(math.sin(self.facing)*6)
        pygame.draw.circle(surf, WHITE, (ex, ey), 3)

        self._draw_sword(surf, sx, sy)

    def _draw_sword(self, surf, sx, sy):
        # hilt position: offset from body toward facing direction
        hilt_x = sx + int(math.cos(self.facing) * 14)
        hilt_y = (sy - 6) + int(math.sin(self.facing) * 14)

        if self.swinging:
            # draw arc guide (faint)
            arc_surf = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
            base_a = self.swing_base
            sweep = math.pi
            steps = 30
            for i in range(steps):
                a = base_a - sweep/2 + sweep*(i/steps)
                tip_x = hilt_x + int(math.cos(a) * 50)
                tip_y = hilt_y + int(math.sin(a) * 50)
                alpha = int(40 * math.sin(math.pi * i / steps))
                pygame.draw.circle(arc_surf, (255,255,200,alpha), (tip_x, tip_y), 3)
            surf.blit(arc_surf, (0,0))

        # current sword angle
        a = self.sword_arc_angle()
        tip_x = hilt_x + int(math.cos(a) * 52)
        tip_y = hilt_y + int(math.sin(a) * 52)

        # blade
        perp = a + math.pi/2
        bw = 3
        blade_pts = [
            (hilt_x + int(math.cos(perp)*bw), hilt_y + int(math.sin(perp)*bw)),
            (hilt_x - int(math.cos(perp)*bw), hilt_y - int(math.sin(perp)*bw)),
            (tip_x,  tip_y),
        ]
        pygame.draw.polygon(surf, SWORD_C, blade_pts)
        pygame.draw.polygon(surf, (180,180,200), blade_pts, 1)

        # guard
        gx = hilt_x + int(math.cos(a) * 8)
        gy = hilt_y + int(math.sin(a) * 8)
        pygame.draw.line(surf, SWORD_G,
                         (gx + int(math.cos(perp)*10), gy + int(math.sin(perp)*10)),
                         (gx - int(math.cos(perp)*10), gy - int(math.sin(perp)*10)), 4)
        # handle
        pygame.draw.line(surf, SWORD_G, (hilt_x, hilt_y), (gx, gy), 5)

# ── Draw world background ──────────────────────────────────────────────────
def draw_background(surf):
    surf.fill(SKY)
    # tiled dark grass patches
    for gx, gy, gr, seed in grass_tufts:
        sx, sy = camera.apply(gx, gy)
        if not (-20 < sx < WIDTH+20 and -20 < sy < HEIGHT+20):
            continue
        rng = random.Random(seed)
        col = (60 + rng.randint(0,30), 100 + rng.randint(0,30), 40 + rng.randint(0,20))
        pygame.draw.circle(surf, col, (sx, sy), gr)

# ── HUD ────────────────────────────────────────────────────────────────────
def draw_hud(surf, player):
    # HP bar
    bw, bh = 200, 18
    bx, by = 14, 14
    pygame.draw.rect(surf, (40,40,40), (bx-2, by-2, bw+4, bh+4), border_radius=4)
    pygame.draw.rect(surf, RED,        (bx, by, bw, bh), border_radius=3)
    pygame.draw.rect(surf, GREEN,      (bx, by, int(bw*player.hp/player.max_hp), bh),
                     border_radius=3)
    label = font_sml.render(f"HP  {player.hp}/{player.max_hp}", True, WHITE)
    surf.blit(label, (bx+4, by+2))

    # inventory
    ix, iy = 14, 44
    icons = [("🪵", player.wood, CHIP_WOOD), ("🪨", player.stone, CHIP_STONE)]
    for i, (icon, count, col) in enumerate(icons):
        pygame.draw.rect(surf, (30,30,30), (ix + i*110, iy, 100, 30), border_radius=4)
        pygame.draw.rect(surf, col,        (ix + i*110 + 4, iy+4, 22, 22), border_radius=3)
        t = font_med.render(f" x{count}", True, WHITE)
        surf.blit(t, (ix + i*110 + 28, iy+6))

    # controls hint (bottom)
    hints = ["WASD/Arrows: Move    |    LMB / Space: Swing sword    |    Mine trees & stones!"]
    ht = font_sml.render(hints[0], True, (220,220,220))
    surf.blit(ht, (WIDTH//2 - ht.get_width()//2, HEIGHT - 24))

# ── Main loop ──────────────────────────────────────────────────────────────
def main():
    player = Player()
    global world_objects, particles

    running = True
    while running:
        dt = clock.tick(FPS)

        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
            if event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    running = False
                if event.key in (pygame.K_SPACE, pygame.K_z):
                    player.start_swing()
            if event.type == pygame.MOUSEBUTTONDOWN:
                if event.button == 1:
                    # aim toward mouse on click
                    mx, my = pygame.mouse.get_pos()
                    wx, wy = mx + camera.ox, my + camera.oy
                    player.facing = math.atan2(wy - player.y, wx - player.x)
                    player.start_swing()

        # update
        player.update()
        camera.update(player.x, player.y)
        player.check_hits(world_objects)
        for obj in world_objects:
            obj.update()
        world_objects = [o for o in world_objects if o.alive]
        for p in particles:
            p.update()
        particles = [p for p in particles if p.life > 0]

        # aim facing toward mouse continuously (optional feel-good feature)
        mx, my = pygame.mouse.get_pos()
        wx, wy = mx + camera.ox, my + camera.oy
        if not player.swinging and not (player.dx or player.dy):
            player.facing = math.atan2(wy - player.y, wx - player.x)

        # draw
        draw_background(screen)
        # sort objects by y for depth
        for obj in sorted(world_objects, key=lambda o: o.y):
            obj.draw(screen)
        for p in particles:
            p.draw(screen)
        player.draw(screen)
        draw_hud(screen, player)

        pygame.display.flip()

    pygame.quit()
    sys.exit()

if __name__ == "__main__":
    main()