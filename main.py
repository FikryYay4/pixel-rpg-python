"""Pixel RPG top-down dengan Pygame (versi maksimal).

Pengembangan materi tile-based KidsCanCode + dasar Pygame Clear Code:
game loop, surface, rect, collision, sprite, kamera, game state, sound.
Kontrol: WASD/panah gerak, SPASI/J serang, E bicara/buka peti,
ESC/P pause, ENTER mulai, R main lagi, M mute.
"""
import math
import random
import sys
from array import array

import pygame

TILE = 32
WIDTH, HEIGHT = 800, 600
FPS = 60
random.seed(7)

MAP = [
    "##############################",
    "#....T......T......#....T....#",
    "#.......f..........#....f....#",
    "#......####....f...#..T......#",
    "#..T.P.#..#....T...####......#",
    "#..f...#..#.....f............#",
    "#......####....##......T..f..#",
    "#..............#.............#",
    "#....T....f....##....####....#",
    "#..........T.........#..#....#",
    "#..T....f............####....#",
    "#.......####......f..........#",
    "#.......#..........T....T....#",
    "#..T....#....T.......f.......#",
    "#......f.....................#",
    "#....T......####......T......#",
    "#.....f.....#..#......f......#",
    "#..T........####.....T.......#",
    "#..........f.................#",
    "##############################",
]
WALLS = {(c, r) for r, line in enumerate(MAP) for c, cell in enumerate(line) if cell in "#T"}
SPAWN = next((c, r) for r, line in enumerate(MAP) for c, cell in enumerate(line) if cell == "P")
FLOWERS = [(c, r) for r, line in enumerate(MAP) for c, cell in enumerate(line) if cell == "f"]

# --- sprite pixel art dari peta karakter ---
PALETTE = {
    "k": (35, 35, 45), "s": (240, 200, 160), "h": (90, 55, 30),
    "b": (50, 90, 200), "r": (200, 60, 60), "w": (245, 245, 245),
    "g": (90, 200, 120), "d": (40, 120, 60), "p": (150, 90, 200),
    "y": (250, 210, 80), "o": (230, 140, 50), "n": (120, 80, 45),
}
HERO = [
    "....hhhh....",
    "...hhhhhh...",
    "...ssssss...",
    "...skssk....",
    "....ssss....",
    "..bbbbbbbb..",
    ".sbbbbbbbbs.",
    ".sbbbyybbbs.",
    "...bbbbbb...",
    "...kk..kk...",
    "...kk..kk...",
    "..kkk..kkk..",
]
NPC_SPRITE = [
    "....wwww....",
    "...wwwwww...",
    "...ssssss...",
    "...skssk....",
    "....ssss....",
    "..rrrrrrrr..",
    ".srrrrrrrrs.",
    ".srrryyrrrs.",
    "...rrrrrr...",
    "...nn..nn...",
    "...nn..nn...",
    "..nnn..nnn..",
]
SLIME = [
    "....gggg....",
    "..gggggggg..",
    ".gggggggggg.",
    ".ggkggggkgg.",
    "gggggggggggg",
    "ggddggggddgg",
    ".dddddddddd.",
]
BAT = [
    "pp........pp",
    "ppp..pp..ppp",
    ".pppppppppp.",
    "..ppkppkpp..",
    "...pppppp...",
    "....p..p....",
]
SKELETON = [
    "...wwwwww...",
    "..wwwwwwww..",
    "..wkkwwkkw..",
    "...wwwwww...",
    "....wkkw....",
    "..wwwwwwww..",
    ".w.wwwwww.w.",
    "...w.ww.w...",
    "...ww..ww...",
    "..ww....ww..",
]


def make_sprite(rows, scale=3):
    surf = pygame.Surface((len(rows[0]) * scale, len(rows) * scale), pygame.SRCALPHA)
    for y, row in enumerate(rows):
        for x, ch in enumerate(row):
            if ch in PALETTE:
                pygame.draw.rect(surf, PALETTE[ch], (x * scale, y * scale, scale, scale))
    return surf


def tone(freq, ms, vol=0.25, slide=0):
    rate = 22050
    frames = int(rate * ms / 1000)
    buf = array("h")
    for i in range(frames):
        f = freq + slide * i / frames
        env = 1 - i / frames
        buf.append(int(32767 * vol * env * math.sin(2 * math.pi * f * i / rate)))
    return pygame.mixer.Sound(buffer=buf.tobytes())


class Sounds:
    def __init__(self):
        self.muted = False
        try:
            pygame.mixer.init(22050, -16, 1)
            self.hit = tone(220, 90, 0.3, -120)
            self.hurt = tone(140, 160, 0.35, -60)
            self.pickup = tone(660, 140, 0.25, 440)
            self.chest = tone(523, 300, 0.25, 523)
            self.swing = tone(900, 70, 0.12, -600)
            self.win = tone(784, 500, 0.25, 392)
            self.music = self._music()
            self.music.play(loops=-1)
        except pygame.error:
            self.muted = True

    def _music(self):
        rate = 22050
        notes = [262, 330, 392, 330, 294, 349, 440, 349, 262, 330, 392, 523, 494, 440, 392, 330]
        buf = array("h")
        for freq in notes:
            for i in range(rate // 2):
                env = 0.6 + 0.4 * math.sin(math.pi * i / (rate // 2))
                val = math.sin(2 * math.pi * freq * i / rate) * 0.5
                val += math.sin(2 * math.pi * freq / 2 * i / rate) * 0.3
                buf.append(int(32767 * 0.12 * env * val))
        return pygame.mixer.Sound(buffer=buf.tobytes())

    def play(self, name):
        if not self.muted:
            getattr(self, name).play()

    def toggle_mute(self):
        self.muted = not self.muted
        if self.muted:
            pygame.mixer.pause()
        else:
            pygame.mixer.unpause()


def move(rect, dx, dy):
    rect.x += dx
    rect.y += dy
    for col, row in WALLS:
        wall = pygame.Rect(col * TILE, row * TILE, TILE, TILE)
        if rect.colliderect(wall):
            if dx > 0:
                rect.right = wall.left
            elif dx < 0:
                rect.left = wall.right
            if dy > 0:
                rect.bottom = wall.top
            elif dy < 0:
                rect.top = wall.bottom


class Enemy:
    KINDS = {
        "slime": (60, 1.5, 10, SLIME),
        "bat": (40, 2.4, 8, BAT),
        "skeleton": (100, 1.2, 16, SKELETON),
    }

    def __init__(self, kind, col, row):
        self.kind = kind
        self.hp, self.speed, self.damage, rows = self.KINDS[kind]
        self.max_hp = self.hp
        self.rect = pygame.Rect(col * TILE + 3, row * TILE + 6, 26, 24)
        self.sprite = make_sprite(rows, 3)
        self.flash = 0
        self.wobble = random.uniform(0, 6)

    def update(self, player, frame):
        step = pygame.Vector2(player.center) - pygame.Vector2(self.rect.center)
        if 0 < step.length() < 300:
            step = step.normalize() * self.speed
            if self.kind == "bat":
                step.y += math.sin(frame / 6 + self.wobble) * 1.4
            move(self.rect, step.x, 0)
            move(self.rect, 0, step.y)
        self.flash = max(0, self.flash - 1)

    def draw(self, screen, cam, frame):
        bob = int(math.sin(frame / 8 + self.wobble) * 2)
        pos = (self.rect.centerx - self.sprite.get_width() // 2 - cam.x,
               self.rect.bottom - self.sprite.get_height() - cam.y + bob)
        pygame.draw.ellipse(screen, (0, 0, 0, 60), (self.rect.x - cam.x, self.rect.bottom - 6 - cam.y, 26, 8))
        sprite = self.sprite
        if self.flash:
            sprite = sprite.copy()
            sprite.fill((255, 255, 255, 160), special_flags=pygame.BLEND_RGBA_ADD)
        screen.blit(sprite, pos)
        if self.hp < self.max_hp:
            pygame.draw.rect(screen, (40, 40, 40), (self.rect.x - cam.x, pos[1] - 8, 26, 4))
            pygame.draw.rect(screen, (90, 220, 90), (self.rect.x - cam.x, pos[1] - 8, 26 * self.hp // self.max_hp, 4))


class Particle:
    def __init__(self, x, y, color, speed=2.4, life=26, size=4, gravity=0.08):
        angle = random.uniform(0, math.tau)
        vel = random.uniform(0.4, speed)
        self.pos = pygame.Vector2(x, y)
        self.vel = pygame.Vector2(math.cos(angle) * vel, math.sin(angle) * vel - 1)
        self.color, self.life, self.size, self.gravity = color, life, size, gravity

    def update(self):
        self.pos += self.vel
        self.vel.y += self.gravity
        self.life -= 1

    def draw(self, screen, cam):
        pygame.draw.rect(screen, self.color,
                         (self.pos.x - cam.x, self.pos.y - cam.y, self.size, self.size))


def burst(particles, x, y, color, count=14):
    particles += [Particle(x, y, color) for _ in range(count)]


def draw_map(screen, cam, frame):
    for row, line in enumerate(MAP):
        for col, cell in enumerate(line):
            x, y = col * TILE - cam.x, row * TILE - cam.y
            if x < -TILE or y < -TILE or x > WIDTH or y > HEIGHT:
                continue
            grass = (92, 168, 88) if (row + col) % 2 == 0 else (80, 154, 80)
            pygame.draw.rect(screen, grass, (x, y, TILE, TILE))
            if (row * 31 + col * 17) % 7 == 0:
                pygame.draw.line(screen, (66, 138, 66), (x + 8, y + 24), (x + 6, y + 16), 2)
                pygame.draw.line(screen, (66, 138, 66), (x + 22, y + 26), (x + 24, y + 18), 2)
            if cell == "#":
                pygame.draw.rect(screen, (104, 90, 76), (x, y, TILE, TILE))
                pygame.draw.rect(screen, (132, 116, 98), (x, y, TILE, 9))
                pygame.draw.line(screen, (84, 72, 60), (x, y + 20), (x + TILE, y + 20), 2)
            elif cell == "T":
                sway = int(math.sin(frame / 30 + col) * 1.5)
                pygame.draw.ellipse(screen, (0, 0, 0, 50), (x + 4, y + 24, 24, 7))
                pygame.draw.rect(screen, (101, 67, 33), (x + 13, y + 18, 6, 12))
                pygame.draw.circle(screen, (34, 96, 48), (x + 16 + sway, y + 13), 14)
                pygame.draw.circle(screen, (48, 122, 60), (x + 10 + sway, y + 9), 9)
                pygame.draw.circle(screen, (64, 148, 74), (x + 20 + sway, y + 8), 8)
            elif cell == "f":
                for dx, dy, color in ((9, 12, (240, 120, 160)), (20, 20, (250, 220, 90)), (14, 24, (240, 240, 255))):
                    pygame.draw.circle(screen, color, (x + dx, y + dy), 3)
                    pygame.draw.circle(screen, (250, 180, 60), (x + dx, y + dy), 1)


def draw_chest(screen, rect, cam, opened, frame):
    x, y = rect.x - cam.x, rect.y - cam.y
    glow = int(120 + 80 * math.sin(frame / 10)) if not opened else 0
    if glow:
        halo = pygame.Surface((64, 64), pygame.SRCALPHA)
        pygame.draw.circle(halo, (255, 220, 100, glow // 3), (32, 32), 30)
        screen.blit(halo, (x - 16, y - 18))
    pygame.draw.rect(screen, (130, 85, 40), (x, y + 8, 32, 22), border_radius=3)
    pygame.draw.rect(screen, (160, 105, 50), (x, y, 32, 12), border_radius=4)
    pygame.draw.rect(screen, (250, 210, 80), (x + 13, y + 8, 6, 12))
    if opened:
        pygame.draw.rect(screen, (90, 60, 30), (x + 3, y + 10, 26, 8))


def button(screen, font, text, rect, mouse):
    hover = rect.collidepoint(mouse)
    pygame.draw.rect(screen, (70, 120, 80) if hover else (48, 88, 60), rect, border_radius=10)
    pygame.draw.rect(screen, (255, 220, 120), rect, 2, border_radius=10)
    label = font.render(text, True, (255, 255, 255))
    screen.blit(label, label.get_rect(center=rect.center))
    return hover


def main():
    pygame.init()
    screen = pygame.display.set_mode((WIDTH, HEIGHT))
    pygame.display.set_caption("Pixel RPG - Petualangan Desa")
    clock = pygame.time.Clock()
    sounds = Sounds()
    font = pygame.font.SysFont(None, 30)
    small = pygame.font.SysFont(None, 24)
    big = pygame.font.SysFont(None, 72)
    shot = sys.argv[sys.argv.index("--screenshot") + 1] if "--screenshot" in sys.argv else None
    hero = make_sprite(HERO, 3)
    npc_sprite = make_sprite(NPC_SPRITE, 3)

    def reset():
        return {
            "player": pygame.Rect(SPAWN[0] * TILE + 4, SPAWN[1] * TILE + 4, 24, 24),
            "hp": 100, "coins": 0, "damage": 20, "weapon": "Pedang Kayu",
            "enemies": [Enemy("slime", 14, 10), Enemy("slime", 24, 6), Enemy("bat", 20, 14),
                        Enemy("bat", 8, 16), Enemy("skeleton", 26, 16), Enemy("slime", 18, 3)],
            "potions": [pygame.Rect(8 * TILE + 6, 14 * TILE + 6, 20, 20),
                        pygame.Rect(25 * TILE + 6, 11 * TILE + 6, 20, 20)],
            "chests": [(pygame.Rect(27 * TILE, 2 * TILE + 2, 32, 30), False),
                       (pygame.Rect(3 * TILE, 17 * TILE + 2, 32, 30), False)],
            "npc": pygame.Rect(7 * TILE + 4, 2 * TILE + 4, 24, 24),
            "dialog": False, "hurt": 0, "swing": 0, "facing": 1, "message": "", "msg_time": 0,
        }

    g = reset()
    particles = []
    state = "play" if shot else "menu"
    frame = 0
    running = True
    while running:
        frame += 1
        mouse = pygame.mouse.get_pos()
        clicked = False
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
            if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                clicked = True
            if event.type == pygame.KEYDOWN:
                if event.key == pygame.K_m:
                    sounds.toggle_mute()
                if state == "menu" and event.key in (pygame.K_RETURN, pygame.K_SPACE):
                    state = "play"
                elif state == "play" and event.key in (pygame.K_ESCAPE, pygame.K_p):
                    state = "pause"
                elif state == "pause" and event.key in (pygame.K_ESCAPE, pygame.K_p, pygame.K_RETURN):
                    state = "play"
                elif state in ("gameover", "win") and event.key == pygame.K_r:
                    g, particles, state = reset(), [], "play"
                elif state == "play" and event.key in (pygame.K_SPACE, pygame.K_j) and g["swing"] == 0:
                    g["swing"] = 12
                    sounds.play("swing")
                    hitbox = g["player"].inflate(64, 56)
                    hitbox.x += g["facing"] * 22
                    for enemy in list(g["enemies"]):
                        if hitbox.colliderect(enemy.rect):
                            enemy.hp -= g["damage"]
                            enemy.flash = 6
                            sounds.play("hit")
                            burst(particles, enemy.rect.centerx, enemy.rect.centery, (120, 230, 140))
                            if enemy.hp <= 0:
                                g["enemies"].remove(enemy)
                                g["coins"] += random.randint(5, 15)
                                burst(particles, enemy.rect.centerx, enemy.rect.centery, (250, 220, 90), 22)
                                g["message"], g["msg_time"] = f"{enemy.kind.capitalize()} kalah! +koin", 150
                elif state == "play" and event.key == pygame.K_e:
                    if g["player"].inflate(52, 52).colliderect(g["npc"]):
                        g["dialog"] = not g["dialog"]
                    for i, (chest, opened) in enumerate(g["chests"]):
                        if not opened and g["player"].inflate(52, 52).colliderect(chest):
                            g["chests"][i] = (chest, True)
                            sounds.play("chest")
                            burst(particles, chest.centerx, chest.top, (250, 220, 90), 26)
                            if i == 0:
                                g["damage"], g["weapon"] = 40, "Pedang Baja"
                                g["message"] = "Peti harta: Pedang Baja! Damage naik."
                            else:
                                g["coins"] += 50
                                g["hp"] = min(100, g["hp"] + 50)
                                g["message"] = "Peti harta: 50 koin + HP pulih!"
                            g["msg_time"] = 220

        if state in ("menu", "pause", "gameover", "win"):
            draw_map(screen, pygame.Vector2(0, 0), frame)
            veil = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
            veil.fill((16, 28, 22, 205))
            screen.blit(veil, (0, 0))
            titles = {"menu": "PIXEL RPG", "pause": "PAUSE", "gameover": "GAME OVER", "win": "DESA SELAMAT!"}
            title = big.render(titles[state], True, (255, 220, 120))
            screen.blit(title, title.get_rect(center=(WIDTH // 2, 150)))
            sub = {"menu": "Petualangan Desa - kalahkan semua monster!",
                   "pause": "Istirahat dulu, petualang.",
                   "gameover": f"Koin terkumpul: {g['coins']}",
                   "win": f"Semua monster kalah. Koin: {g['coins']}"}[state]
            label = font.render(sub, True, (255, 255, 255))
            screen.blit(label, label.get_rect(center=(WIDTH // 2, 215)))
            buttons = []
            if state == "menu":
                buttons = [("MULAI MAIN", "play"), ("KELUAR", "quit")]
            elif state == "pause":
                buttons = [("RESUME", "play"), ("MULAI ULANG", "restart"), ("MENU UTAMA", "menu"), ("KELUAR", "quit")]
            else:
                buttons = [("MAIN LAGI", "restart"), ("MENU UTAMA", "menu"), ("KELUAR", "quit")]
            for i, (text, action) in enumerate(buttons):
                rect = pygame.Rect(WIDTH // 2 - 130, 270 + i * 62, 260, 48)
                if button(screen, font, text, rect, mouse) and clicked:
                    if action == "quit":
                        running = False
                    elif action == "restart":
                        g, particles, state = reset(), [], "play"
                    else:
                        state = action
            hint = small.render("Gerak WASD/panah | Serang SPASI | Interaksi E | Pause ESC | Mute M", True, (200, 220, 200))
            screen.blit(hint, hint.get_rect(center=(WIDTH // 2, HEIGHT - 36)))
            pygame.display.flip()
            clock.tick(FPS)
            if shot and frame >= 5:
                pygame.image.save(screen, shot)
                running = False
            continue

        # --- gameplay ---
        keys = pygame.key.get_pressed()
        dx = (keys[pygame.K_RIGHT] or keys[pygame.K_d]) - (keys[pygame.K_LEFT] or keys[pygame.K_a])
        dy = (keys[pygame.K_DOWN] or keys[pygame.K_s]) - (keys[pygame.K_UP] or keys[pygame.K_w])
        if dx:
            g["facing"] = dx
        speed = 3.4
        move(g["player"], dx * speed, 0)
        move(g["player"], 0, dy * speed)
        if (dx or dy) and frame % 6 == 0:
            particles.append(Particle(g["player"].centerx, g["player"].bottom, (210, 200, 170), 0.7, 18, 3, -0.02))
        for enemy in g["enemies"]:
            enemy.update(g["player"], frame)
            if g["player"].colliderect(enemy.rect) and g["hurt"] == 0:
                g["hp"] -= enemy.damage
                g["hurt"] = 55
                sounds.play("hurt")
                burst(particles, g["player"].centerx, g["player"].centery, (240, 90, 90), 10)
        g["hurt"] = max(0, g["hurt"] - 1)
        g["swing"] = max(0, g["swing"] - 1)
        g["msg_time"] = max(0, g["msg_time"] - 1)
        for potion in list(g["potions"]):
            if g["player"].colliderect(potion):
                g["potions"].remove(potion)
                g["hp"] = min(100, g["hp"] + 40)
                sounds.play("pickup")
                burst(particles, potion.centerx, potion.centery, (240, 120, 160), 16)
                g["message"], g["msg_time"] = "Potion! HP +40", 150
        if frame % 20 == 0:
            particles.append(Particle(random.randint(0, len(MAP[0]) * TILE), random.randint(0, len(MAP) * TILE),
                                      (255, 240, 170), 0.35, 70, 2, -0.015))
        for particle in list(particles):
            particle.update()
            if particle.life <= 0:
                particles.remove(particle)
        if g["hp"] <= 0:
            state = "gameover"
        elif not g["enemies"]:
            state = "win"
            sounds.play("win")

        cam = pygame.Vector2(
            max(0, min(g["player"].centerx - WIDTH // 2, len(MAP[0]) * TILE - WIDTH)),
            max(0, min(g["player"].centery - HEIGHT // 2, len(MAP) * TILE - HEIGHT)),
        )
        draw_map(screen, cam, frame)
        for chest, opened in g["chests"]:
            draw_chest(screen, chest, cam, opened, frame)
        for potion in g["potions"]:
            bob = int(math.sin(frame / 9) * 3)
            rect = potion.move(-cam.x, -cam.y + bob)
            pygame.draw.rect(screen, (220, 60, 80), rect, border_radius=6)
            pygame.draw.rect(screen, (255, 255, 255), rect.inflate(-13, -7))
            pygame.draw.rect(screen, (160, 40, 60), (rect.centerx - 3, rect.top - 5, 6, 6))
        npc_pos = (g["npc"].centerx - npc_sprite.get_width() // 2 - cam.x,
                   g["npc"].bottom - npc_sprite.get_height() - cam.y)
        screen.blit(npc_sprite, npc_pos)
        for enemy in g["enemies"]:
            enemy.draw(screen, cam, frame)
        hero_sprite = pygame.transform.flip(hero, g["facing"] < 0, False)
        if g["hurt"] % 10 >= 5:
            hero_sprite = hero_sprite.copy()
            hero_sprite.set_alpha(120)
        walk_bob = int(abs(math.sin(frame / 5)) * 3) if (dx or dy) else 0
        hero_pos = (g["player"].centerx - hero.get_width() // 2 - cam.x,
                    g["player"].bottom - hero.get_height() - cam.y - walk_bob)
        pygame.draw.ellipse(screen, (0, 0, 0, 60), (g["player"].x - cam.x, g["player"].bottom - 6 - cam.y, 24, 8))
        screen.blit(hero_sprite, hero_pos)
        if g["swing"]:
            arc = pygame.Rect(0, 0, 76, 76)
            arc.center = (g["player"].centerx - cam.x + g["facing"] * 24, g["player"].centery - cam.y)
            start = -0.6 if g["facing"] > 0 else 2.2
            pygame.draw.arc(screen, (255, 255, 255), arc, start, start + 2.0, 6)
            pygame.draw.arc(screen, (160, 220, 255), arc.inflate(-14, -14), start, start + 2.0, 3)
        for particle in particles:
            particle.draw(screen, cam)

        # suasana: vignette hangat
        vignette = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
        pygame.draw.ellipse(vignette, (255, 190, 90, 26), (-WIDTH // 3, -HEIGHT // 2, WIDTH, HEIGHT))
        pygame.draw.rect(vignette, (10, 20, 40, 34), (0, HEIGHT - 90, WIDTH, 90))
        screen.blit(vignette, (0, 0))

        # HUD
        pygame.draw.rect(screen, (20, 26, 22, 190), (12, 12, 300, 86), border_radius=10)
        pygame.draw.rect(screen, (40, 40, 40), (22, 22, 204, 20))
        pygame.draw.rect(screen, (220, 60, 60), (24, 24, max(0, g["hp"]) * 2, 16))
        screen.blit(small.render(f"HP {max(0, g['hp'])}/100", True, (255, 255, 255)), (232, 20))
        screen.blit(small.render(f"Koin: {g['coins']}   Musuh: {len(g['enemies'])}", True, (255, 230, 150)), (22, 48))
        screen.blit(small.render(f"Senjata: {g['weapon']} (dmg {g['damage']})", True, (200, 225, 255)), (22, 72))
        screen.blit(small.render("ESC pause | M mute", True, (220, 220, 220)), (WIDTH - 170, 16))
        if g["player"].inflate(52, 52).colliderect(g["npc"]) and not g["dialog"]:
            screen.blit(font.render("Tekan E untuk bicara", True, (255, 255, 255)), (WIDTH // 2 - 105, HEIGHT - 64))
        for chest, opened in g["chests"]:
            if not opened and g["player"].inflate(52, 52).colliderect(chest):
                screen.blit(font.render("Tekan E untuk buka peti harta", True, (255, 230, 150)), (WIDTH // 2 - 150, HEIGHT - 64))
        if g["dialog"]:
            pygame.draw.rect(screen, (18, 22, 34), (50, HEIGHT - 124, WIDTH - 100, 92), border_radius=12)
            pygame.draw.rect(screen, (255, 220, 120), (50, HEIGHT - 124, WIDTH - 100, 92), 2, border_radius=12)
            screen.blit(font.render("Penjaga Desa:", True, (255, 220, 120)), (72, HEIGHT - 108))
            screen.blit(small.render("Monster menyerang desa! Buka peti harta di timur laut", True, (255, 255, 255)), (72, HEIGHT - 74))
            screen.blit(small.render("untuk Pedang Baja, lalu kalahkan semuanya.", True, (255, 255, 255)), (72, HEIGHT - 50))
        if g["msg_time"]:
            label = font.render(g["message"], True, (255, 240, 170))
            screen.blit(label, label.get_rect(center=(WIDTH // 2, 128)))
        pygame.display.flip()
        clock.tick(FPS)
        if shot and frame >= 30:
            pygame.image.save(screen, shot)
            running = False
    pygame.quit()


if __name__ == "__main__":
    main()
