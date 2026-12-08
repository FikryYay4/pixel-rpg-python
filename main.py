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
        self.cooldown = random.randint(120, 260)
        self.dash = 0

    def update(self, player, frame):
        self.cooldown -= 1
        step = pygame.Vector2(player.center) - pygame.Vector2(self.rect.center)
        if 0 < step.length() < 300:
            speed = self.speed
            if self.kind == "bat" and self.cooldown <= 0:
                self.dash, self.cooldown = 22, 240
            if self.dash > 0:
                speed *= 3.2
                self.dash -= 1
            step = step.normalize() * speed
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


PROPS = [("house", 1, 7), ("house", 24, 1), ("fence", 5, 8), ("fence", 6, 8), ("fence", 21, 12),
         ("lamp", 10, 2), ("lamp", 18, 16), ("lamp", 4, 12), ("rock", 12, 7), ("rock", 23, 15),
         ("bush", 9, 11), ("bush", 20, 4), ("bush", 6, 15), ("sign", 8, 3), ("barrel", 3, 9),
         ("barrel", 26, 9), ("well", 16, 12), ("campfire", 13, 15)]


def draw_props(screen, cam, frame):
    for kind, col, row in PROPS:
        x, y = col * TILE - cam.x, row * TILE - cam.y
        if x < -90 or y < -90 or x > WIDTH + 90 or y > HEIGHT + 90:
            continue
        if kind == "house":
            pygame.draw.rect(screen, (238, 222, 190), (x, y + 22, 62, 42))
            pygame.draw.polygon(screen, (176, 76, 56), [(x - 5, y + 24), (x + 31, y - 6), (x + 67, y + 24)])
            pygame.draw.rect(screen, (110, 72, 42), (x + 24, y + 38, 15, 26))
            pygame.draw.rect(screen, (255, 226, 140), (x + 7, y + 34, 12, 12))
            pygame.draw.rect(screen, (255, 226, 140), (x + 44, y + 34, 12, 12))
        elif kind == "fence":
            for i in range(3):
                pygame.draw.rect(screen, (150, 108, 66), (x + i * 11, y + 10, 6, 20))
            pygame.draw.rect(screen, (170, 126, 78), (x, y + 15, 32, 5))
        elif kind == "lamp":
            glow = pygame.Surface((70, 70), pygame.SRCALPHA)
            pygame.draw.circle(glow, (255, 214, 110, 54 + int(18 * math.sin(frame / 9 + col))), (35, 35), 32)
            screen.blit(glow, (x - 19, y - 24))
            pygame.draw.rect(screen, (70, 60, 50), (x + 14, y + 8, 4, 24))
            pygame.draw.rect(screen, (255, 224, 130), (x + 9, y, 14, 14), border_radius=3)
        elif kind == "rock":
            pygame.draw.ellipse(screen, (128, 134, 140), (x + 2, y + 14, 28, 16))
            pygame.draw.ellipse(screen, (156, 162, 168), (x + 7, y + 9, 18, 13))
        elif kind == "bush":
            pygame.draw.circle(screen, (52, 128, 66), (x + 11, y + 20), 10)
            pygame.draw.circle(screen, (68, 150, 80), (x + 21, y + 17), 11)
            pygame.draw.circle(screen, (240, 120, 160), (x + 16, y + 14), 2)
        elif kind == "sign":
            pygame.draw.rect(screen, (110, 76, 44), (x + 14, y + 14, 4, 18))
            pygame.draw.rect(screen, (176, 132, 80), (x + 2, y + 2, 28, 15), border_radius=2)
        elif kind == "barrel":
            pygame.draw.rect(screen, (146, 98, 56), (x + 6, y + 8, 20, 24), border_radius=5)
            pygame.draw.line(screen, (100, 66, 36), (x + 6, y + 16), (x + 26, y + 16), 3)
            pygame.draw.line(screen, (100, 66, 36), (x + 6, y + 25), (x + 26, y + 25), 3)
        elif kind == "well":
            pygame.draw.ellipse(screen, (130, 130, 136), (x, y + 16, 34, 16))
            pygame.draw.ellipse(screen, (70, 140, 190), (x + 5, y + 19, 24, 10))
            pygame.draw.rect(screen, (110, 76, 44), (x + 3, y, 4, 20))
            pygame.draw.rect(screen, (110, 76, 44), (x + 27, y, 4, 20))
            pygame.draw.polygon(screen, (176, 76, 56), [(x - 2, y + 2), (x + 17, y - 10), (x + 36, y + 2)])
        elif kind == "campfire":
            for i in range(5):
                pygame.draw.circle(screen, (120, 120, 126), (x + 6 + i * 6, y + 26), 4)
            flicker = int(math.sin(frame / 4) * 3)
            pygame.draw.polygon(screen, (240, 120, 40), [(x + 7, y + 26), (x + 16, y + 4 + flicker), (x + 25, y + 26)])
            pygame.draw.polygon(screen, (255, 210, 90), [(x + 11, y + 26), (x + 16, y + 13 - flicker), (x + 21, y + 26)])
            if frame % 9 == 0:
                pass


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
                       (pygame.Rect(3 * TILE, 17 * TILE + 2, 32, 30), False),
                       (pygame.Rect(15 * TILE, 17 * TILE + 2, 32, 30), False)],
            "npc": pygame.Rect(7 * TILE + 4, 2 * TILE + 4, 24, 24),
            "dialog": False, "hurt": 0, "swing": 0, "facing": 1, "message": "", "msg_time": 0,
            "stage": 1, "arrows": [], "bones": [], "dash_cd": 0, "heal_cd": 0, "rare": "", "rare_time": 0,
            "charge": 0, "stamina": 100, "numbers": [], "shake": 0, "story": 420,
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
                elif state == "play" and event.key == pygame.K_LSHIFT and g["dash_cd"] == 0:
                    g["dash_cd"] = 180
                    move(g["player"], g["facing"] * 74, 0)
                    burst(particles, g["player"].centerx, g["player"].centery, (160, 220, 255), 18)
                    g["message"], g["msg_time"] = "Skill bawaan: Dash Angin!", 130
                elif state == "play" and event.key == pygame.K_q and g["heal_cd"] == 0:
                    g["heal_cd"] = 900
                    g["hp"] = min(100, g["hp"] + 35)
                    sounds.play("pickup")
                    burst(particles, g["player"].centerx, g["player"].centery, (140, 255, 170), 22)
                    g["message"], g["msg_time"] = "Skill bawaan: Cahaya Penyembuh +35 HP", 160
                elif state == "play" and event.key == pygame.K_e:
                    if g["player"].inflate(52, 52).colliderect(g["npc"]):
                        g["dialog"] = not g["dialog"]
                    for i, (chest, opened) in enumerate(g["chests"]):
                        if not opened and g["player"].inflate(52, 52).colliderect(chest):
                            g["chests"][i] = (chest, True)
                            sounds.play("chest")
                            burst(particles, chest.centerx, chest.top, (250, 220, 90), 26)
                            loot = random.choices(
                                ["pedang", "busur", "koin", "potion", "zirah", "permata"],
                                weights=[18, 14, 30, 20, 10, 8])[0]
                            if loot == "pedang":
                                g["damage"] += 20
                                g["weapon"] = "Pedang Baja" if g["damage"] < 60 else "Pedang Legendaris"
                                g["rare"] = f"ITEM LANGKA! {g['weapon']} (damage {g['damage']})"
                            elif loot == "busur":
                                g["damage"] += 10
                                g["rare"] = "ITEM LANGKA! Busur Peri (panah K lebih kuat)"
                            elif loot == "koin":
                                amount = random.randint(30, 90)
                                g["coins"] += amount
                                g["message"] = f"Peti harta: {amount} koin!"
                            elif loot == "potion":
                                g["hp"] = 100
                                g["message"] = "Peti harta: Elixir, HP penuh!"
                            elif loot == "zirah":
                                g["hp"] = min(140, g["hp"] + 40)
                                g["rare"] = "ITEM LANGKA! Zirah Ksatria (+40 HP)"
                            else:
                                g["coins"] += 150
                                g["rare"] = "ITEM SANGAT LANGKA! Permata Naga (+150 koin)"
                            if g["rare"]:
                                g["rare_time"] = 260
                            g["msg_time"] = 220

        if state in ("menu", "pause", "gameover", "win"):
            draw_map(screen, pygame.Vector2(0, 0), frame)
            veil = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
            veil.fill((16, 28, 22, 205))
            screen.blit(veil, (0, 0))
            titles = {"menu": "PIXEL RPG", "pause": "PAUSE", "gameover": "GAME OVER", "win": "TERIMA KASIH!"}
            title = big.render(titles[state], True, (255, 220, 120))
            screen.blit(title, title.get_rect(center=(WIDTH // 2, 150)))
            sub = {"menu": "Petualangan Desa - kalahkan semua monster!",
                   "pause": "Istirahat dulu, petualang.",
                   "gameover": f"Koin terkumpul: {g['coins']}",
                   "win": f"Terima kasih sudah memainkan demo ini! Koin: {g['coins']}"}[state]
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
            hint = small.render("WASD gerak | SPASI pedang | tahan K tarik panah, lepas tembak | SHIFT dash | Q heal", True, (200, 220, 200))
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
        g["dash_cd"] = max(0, g["dash_cd"] - 1)
        g["heal_cd"] = max(0, g["heal_cd"] - 1)
        g["rare_time"] = max(0, g["rare_time"] - 1)
        drawing = keys[pygame.K_k] or keys[pygame.K_l]
        if drawing and g["stamina"] > 0:
            g["charge"] = min(100, g["charge"] + 2.2)
            g["stamina"] = max(0, g["stamina"] - 0.55)
            if g["charge"] >= 100 and frame % 4 == 0:
                burst(particles, g["player"].centerx + g["facing"] * 26, g["player"].centery,
                      (255, 220, 100), 2)
        elif g["charge"] > 0:
            power = 0.45 + g["charge"] / 100 * 1.5
            g["arrows"].append([pygame.Vector2(g["player"].center), g["facing"], power])
            sounds.play("swing")
            g["shake"] = 5 if g["charge"] >= 100 else 2
            g["charge"] = 0
        else:
            g["stamina"] = min(100, g["stamina"] + 0.8)
        for arrow in list(g["arrows"]):
            arrow[0].x += arrow[1] * 9 * arrow[2]
            if frame % 2 == 0:
                particles.append(Particle(arrow[0].x, arrow[0].y, (255, 240, 190), 0.25, 14, 2, 0))
            rect = pygame.Rect(arrow[0].x - 8, arrow[0].y - 2, 16, 4)
            if not (0 < arrow[0].x < len(MAP[0]) * TILE):
                g["arrows"].remove(arrow)
                continue
            for enemy in list(g["enemies"]):
                if rect.colliderect(enemy.rect):
                    enemy.hp -= int(g["damage"] * arrow[2])
                    enemy.flash = 6
                    g["numbers"].append([enemy.rect.centerx, enemy.rect.top - 14, str(int(g["damage"] * arrow[2])), 46, (255, 240, 150)])
                    sounds.play("hit")
                    burst(particles, enemy.rect.centerx, enemy.rect.centery, (255, 230, 150))
                    g["arrows"].remove(arrow)
                    if enemy.hp <= 0:
                        g["enemies"].remove(enemy)
                        g["coins"] += random.randint(5, 15)
                    break
        for enemy in list(g["enemies"]):
            if enemy.kind == "skeleton" and enemy.cooldown <= 0:
                enemy.cooldown = 260
                direction = (pygame.Vector2(g["player"].center) - pygame.Vector2(enemy.rect.center))
                if direction.length():
                    g["bones"].append([pygame.Vector2(enemy.rect.center), direction.normalize() * 4.2])
                    g["message"], g["msg_time"] = "Skeleton melempar tulang!", 110
            if enemy.kind == "slime" and enemy.hp <= enemy.max_hp // 2 and enemy.cooldown <= 0:
                enemy.cooldown = 99999
                baby = Enemy("slime", enemy.rect.x // TILE, enemy.rect.y // TILE)
                baby.hp = baby.max_hp = 30
                baby.rect.x += 34
                g["enemies"].append(baby)
                g["message"], g["msg_time"] = "Slime membelah diri!", 130
        for bone in list(g["bones"]):
            bone[0] += bone[1]
            if pygame.Rect(bone[0].x - 5, bone[0].y - 5, 10, 10).colliderect(g["player"]) and g["hurt"] == 0:
                g["hp"] -= 12
                g["hurt"] = 55
                sounds.play("hurt")
                g["bones"].remove(bone)
            elif not (0 < bone[0].x < len(MAP[0]) * TILE and 0 < bone[0].y < len(MAP) * TILE):
                g["bones"].remove(bone)
        g["hurt"] = max(0, g["hurt"] - 1)
        g["swing"] = max(0, g["swing"] - 1)
        g["msg_time"] = max(0, g["msg_time"] - 1)
        g["shake"] = max(0, g["shake"] - 1)
        g["story"] = max(0, g["story"] - 1)
        for number in list(g["numbers"]):
            number[1] -= 0.8
            number[3] -= 1
            if number[3] <= 0:
                g["numbers"].remove(number)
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
        elif not g["enemies"] and g["stage"] == 1:
            g["stage"] = 2
            g["enemies"] = [Enemy("skeleton", 24, 4), Enemy("skeleton", 10, 15),
                            Enemy("bat", 18, 8), Enemy("bat", 26, 13), Enemy("slime", 14, 5)]
            g["chests"].append((pygame.Rect(27 * TILE, 17 * TILE + 2, 32, 30), False))
            g["player"].topleft = (2 * TILE, 17 * TILE)
            g["rare"] = "STAGE 2: DUNGEON BAWAH TANAH"
            g["rare_time"] = 300
            sounds.play("chest")
        elif not g["enemies"] and g["stage"] == 2:
            state = "win"
            sounds.play("win")

        cam = pygame.Vector2(
            max(0, min(g["player"].centerx - WIDTH // 2, len(MAP[0]) * TILE - WIDTH)),
            max(0, min(g["player"].centery - HEIGHT // 2, len(MAP) * TILE - HEIGHT)),
        )
        draw_map(screen, cam, frame)
        draw_props(screen, cam, frame)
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
        # properti senjata di tangan pemain
        hand = pygame.Vector2(g["player"].centerx - cam.x + g["facing"] * 16,
                              g["player"].centery - cam.y + 4)
        swing_angle = (-1.9 + (12 - g["swing"]) / 12 * 2.6) if g["swing"] else 0.7
        tip = hand + pygame.Vector2(math.cos(swing_angle) * g["facing"], math.sin(swing_angle)) * 34
        blade = (250, 220, 90) if "Legendaris" in g["weapon"] else (210, 220, 230) if "Baja" in g["weapon"] else (170, 120, 70)
        pygame.draw.line(screen, blade, hand, tip, 5)
        pygame.draw.line(screen, (90, 60, 30), hand - (tip - hand).normalize() * 7, hand, 5)
        # busur: tali ditarik sesuai charge, panah siap lepas
        bow_c = pygame.Vector2(g["player"].centerx - cam.x + g["facing"] * 24,
                               g["player"].centery - cam.y - 2)
        top = bow_c + pygame.Vector2(0, -24)
        bottom = bow_c + pygame.Vector2(0, 24)
        pull = g["charge"] / 100 * 20
        string_mid = bow_c + pygame.Vector2(-g["facing"] * (4 + pull), 0)
        pygame.draw.arc(screen, (140, 95, 50), pygame.Rect(bow_c.x - 12, bow_c.y - 25, 24, 50),
                        -1.35 if g["facing"] > 0 else 1.8, 1.35 if g["facing"] > 0 else 4.5, 4)
        pygame.draw.line(screen, (245, 245, 245), top, string_mid, 2)
        pygame.draw.line(screen, (245, 245, 245), string_mid, bottom, 2)
        if g["charge"] > 0:
            arrow_tip = bow_c + pygame.Vector2(g["facing"] * 30, 0)
            pygame.draw.line(screen, (230, 200, 150), string_mid, arrow_tip, 3)
            pygame.draw.polygon(screen, (240, 240, 240),
                                [arrow_tip, arrow_tip + pygame.Vector2(-g["facing"] * 8, -4),
                                 arrow_tip + pygame.Vector2(-g["facing"] * 8, 4)])
            if g["charge"] >= 100:
                pygame.draw.circle(screen, (255, 220, 100), arrow_tip, 6, 2)
        for pos, direction, _power in g["arrows"]:
            start = (pos.x - cam.x - direction * 12, pos.y - cam.y)
            end = (pos.x - cam.x + direction * 10, pos.y - cam.y)
            pygame.draw.line(screen, (230, 200, 150), start, end, 3)
            pygame.draw.circle(screen, (240, 240, 240), end, 3)
        for pos, _vel in g["bones"]:
            pygame.draw.circle(screen, (245, 245, 240), (pos.x - cam.x - 5, pos.y - cam.y), 4)
            pygame.draw.circle(screen, (245, 245, 240), (pos.x - cam.x + 5, pos.y - cam.y), 4)
            pygame.draw.line(screen, (245, 245, 240), (pos.x - cam.x - 5, pos.y - cam.y), (pos.x - cam.x + 5, pos.y - cam.y), 4)
        if g["swing"]:
            arc = pygame.Rect(0, 0, 76, 76)
            arc.center = (g["player"].centerx - cam.x + g["facing"] * 24, g["player"].centery - cam.y)
            start = -0.6 if g["facing"] > 0 else 2.2
            pygame.draw.arc(screen, (255, 255, 255), arc, start, start + 2.0, 6)
            pygame.draw.arc(screen, (160, 220, 255), arc.inflate(-14, -14), start, start + 2.0, 3)
        for particle in particles:
            particle.draw(screen, cam)

        # suasana: vignette hangat
        if g["stage"] == 2:
            dungeon = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
            dungeon.fill((18, 16, 44, 92))
            screen.blit(dungeon, (0, 0))
        vignette = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
        pygame.draw.ellipse(vignette, (255, 190, 90, 26), (-WIDTH // 3, -HEIGHT // 2, WIDTH, HEIGHT))
        pygame.draw.rect(vignette, (10, 20, 40, 34), (0, HEIGHT - 90, WIDTH, 90))
        screen.blit(vignette, (0, 0))

        # HUD
        pygame.draw.rect(screen, (20, 26, 22, 190), (12, 12, 300, 96), border_radius=10)
        pygame.draw.rect(screen, (40, 40, 40), (22, 22, 204, 20))
        pygame.draw.rect(screen, (220, 60, 60), (24, 24, max(0, g["hp"]) * 2, 16))
        screen.blit(small.render(f"HP {max(0, g['hp'])}/100", True, (255, 255, 255)), (232, 20))
        pygame.draw.rect(screen, (40, 40, 40), (22, 44, 204, 10))
        pygame.draw.rect(screen, (90, 220, 140), (24, 46, int(g["stamina"]) * 2, 6))
        if g["charge"] > 0:
            pygame.draw.rect(screen, (40, 40, 40), (WIDTH // 2 - 110, HEIGHT - 86, 220, 16))
            color = (255, 210, 80) if g["charge"] >= 100 else (120, 220, 255)
            pygame.draw.rect(screen, color, (WIDTH // 2 - 108, HEIGHT - 84, int(g["charge"]) * 216 // 100, 12))
            label = small.render("TENAGA PANAH" + (" MAX!" if g["charge"] >= 100 else ""), True, (255, 255, 255))
            screen.blit(label, label.get_rect(center=(WIDTH // 2, HEIGHT - 100)))
        screen.blit(small.render(f"Koin: {g['coins']}   Musuh: {len(g['enemies'])}", True, (255, 230, 150)), (22, 58))
        screen.blit(small.render(f"Senjata: {g['weapon']} (dmg {g['damage']})", True, (200, 225, 255)), (22, 78))
        screen.blit(small.render("ESC pause | M mute", True, (220, 220, 220)), (WIDTH - 170, 16))
        dash = "siap" if g["dash_cd"] == 0 else f"{g['dash_cd'] // 60 + 1}d"
        heal = "siap" if g["heal_cd"] == 0 else f"{g['heal_cd'] // 60 + 1}d"
        screen.blit(small.render(f"Stage {g['stage']} | Panah K | Dash SHIFT ({dash}) | Heal Q ({heal})",
                                 True, (255, 255, 255)), (WIDTH - 430, HEIGHT - 30))
        if g["rare_time"]:
            banner = pygame.Rect(WIDTH // 2 - 300, 86, 600, 52)
            pygame.draw.rect(screen, (44, 32, 8), banner, border_radius=12)
            pygame.draw.rect(screen, (255, 210, 80), banner, 3, border_radius=12)
            label = font.render(g["rare"], True, (255, 230, 140))
            screen.blit(label, label.get_rect(center=banner.center))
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
        for x, y, text, _life, color in g["numbers"]:
            screen.blit(font.render(text, True, color), (x - cam.x, y - cam.y))
        if g["story"] and g["stage"] == 1:
            box = pygame.Rect(90, 118, WIDTH - 180, 104)
            pygame.draw.rect(screen, (18, 22, 34, 235), box, border_radius=14)
            pygame.draw.rect(screen, (255, 220, 120), box, 2, border_radius=14)
            screen.blit(font.render("Cerita: Desa diserang monster dari dungeon!", True, (255, 220, 120)), (116, 136))
            screen.blit(small.render("Bicara dengan Penjaga Desa, buka peti harta, kalahkan monster,", True, (255, 255, 255)), (116, 172))
            screen.blit(small.render("lalu turun ke dungeon dan selamatkan desa.", True, (255, 255, 255)), (116, 196))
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
