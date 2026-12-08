"""Pixel RPG top-down dengan Pygame.

Pengembangan dari materi tile-based game KidsCanCode dan dasar Pygame
Clear Code: game loop, surface, rect, collision, sprite, dan game state.
"""
import sys

import pygame

TILE = 32
WIDTH, HEIGHT = 640, 480
FPS = 60

# Peta tile: # dinding, . rumput, T pohon (dinding), P pemain
MAP = [
    "##############################",
    "#....T......T......#....T....#",
    "#..P...............#.........#",
    "#......####........#..T......#",
    "#..T...#..#....T...####......#",
    "#......#..#..................#",
    "#......####....##......T.....#",
    "#..............#.............#",
    "#....T.........##....####....#",
    "#..........T.........#..#....#",
    "#..T.................####....#",
    "#.......####.................#",
    "#.......#..........T....T....#",
    "#..T....#....T...............#",
    "#............................#",
    "#....T......####......T......#",
    "#...........#..#.............#",
    "#..T........####.....T.......#",
    "#............................#",
    "##############################",
]
WALLS = {(c, r) for r, line in enumerate(MAP) for c, cell in enumerate(line) if cell in "#T"}
SPAWN = next((c, r) for r, line in enumerate(MAP) for c, cell in enumerate(line) if cell == "P")

COLORS = {
    "grass": (86, 160, 84),
    "grass_dark": (74, 144, 74),
    "wall": (96, 84, 72),
    "wall_top": (122, 106, 90),
    "tree": (38, 102, 52),
    "trunk": (101, 67, 33),
}


def draw_map(screen, cam):
    for row, line in enumerate(MAP):
        for col, cell in enumerate(line):
            x, y = col * TILE - cam.x, row * TILE - cam.y
            grass = COLORS["grass"] if (row + col) % 2 == 0 else COLORS["grass_dark"]
            pygame.draw.rect(screen, grass, (x, y, TILE, TILE))
            if cell == "#":
                pygame.draw.rect(screen, COLORS["wall"], (x, y, TILE, TILE))
                pygame.draw.rect(screen, COLORS["wall_top"], (x, y, TILE, 8))
            elif cell == "T":
                pygame.draw.rect(screen, COLORS["trunk"], (x + 13, y + 20, 6, 10))
                pygame.draw.circle(screen, COLORS["tree"], (x + 16, y + 14), 13)


def move(rect, dx, dy):
    rect.x += dx
    rect.y += dy
    for col, row in WALLS:
        wall = pygame.Rect(col * TILE, row * TILE, TILE, TILE)
        if rect.colliderect(wall):
            if dx > 0: rect.right = wall.left
            elif dx < 0: rect.left = wall.right
            if dy > 0: rect.bottom = wall.top
            elif dy < 0: rect.top = wall.bottom


def chase(slime, player):
    step = pygame.Vector2(player.center) - pygame.Vector2(slime.center)
    if 0 < step.length() < 260:
        step = step.normalize() * 1.6
        move(slime, step.x, 0)
        move(slime, 0, step.y)


def main():
    pygame.init()
    screen = pygame.display.set_mode((WIDTH, HEIGHT))
    pygame.display.set_caption("Pixel RPG")
    clock = pygame.time.Clock()
    shot = sys.argv[sys.argv.index("--screenshot") + 1] if "--screenshot" in sys.argv else None
    player = pygame.Rect(SPAWN[0] * TILE + 4, SPAWN[1] * TILE + 4, 24, 24)
    slime = pygame.Rect(14 * TILE, 10 * TILE, 26, 22)
    font = pygame.font.SysFont(None, 28)
    hp, slime_hp, hurt_cooldown, swing = 100, 60, 0, 0
    potion = pygame.Rect(8 * TILE + 6, 14 * TILE + 6, 20, 20)
    npc = pygame.Rect(5 * TILE + 4, 2 * TILE + 4, 24, 24)
    dialog = False
    state = 'menu' if not shot else 'play'
    frames = 0
    running = True
    while running:
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
            if event.type == pygame.KEYDOWN and state == 'menu' and event.key == pygame.K_RETURN:
                state = 'play'
            elif event.type == pygame.KEYDOWN and state == 'gameover' and event.key == pygame.K_r:
                hp, slime_hp, state = 100, 60, 'play'
                player.topleft = (SPAWN[0] * TILE + 4, SPAWN[1] * TILE + 4)
                slime.topleft = (14 * TILE, 10 * TILE)
            if event.type == pygame.KEYDOWN and event.key == pygame.K_e and player.inflate(48, 48).colliderect(npc):
                dialog = not dialog
            if event.type == pygame.KEYDOWN and event.key == pygame.K_SPACE and swing == 0:
                swing = 12
                if slime_hp > 0 and player.inflate(56, 56).colliderect(slime):
                    slime_hp -= 20
        if hp <= 0:
            state = 'gameover'
        if state != 'play':
            screen.fill((24, 34, 28))
            title = 'PIXEL RPG' if state == 'menu' else 'GAME OVER'
            hint = 'Tekan ENTER untuk mulai' if state == 'menu' else 'Tekan R untuk main lagi'
            big = pygame.font.SysFont(None, 64)
            screen.blit(big.render(title, True, (255, 220, 120)), (WIDTH // 2 - 130, 170))
            screen.blit(font.render(hint, True, (255, 255, 255)), (WIDTH // 2 - 110, 260))
            screen.blit(font.render('Gerak: WASD/panah  Serang: SPASI  Bicara: E', True, (200, 220, 200)), (WIDTH // 2 - 190, 300))
            pygame.display.flip(); clock.tick(FPS); frames += 1
            if shot and frames >= 5:
                pygame.image.save(screen, shot); running = False
            continue
        keys = pygame.key.get_pressed()
        dx = (keys[pygame.K_RIGHT] or keys[pygame.K_d]) - (keys[pygame.K_LEFT] or keys[pygame.K_a])
        dy = (keys[pygame.K_DOWN] or keys[pygame.K_s]) - (keys[pygame.K_UP] or keys[pygame.K_w])
        move(player, dx * 3, 0)
        move(player, 0, dy * 3)
        cam = pygame.Vector2(
            max(0, min(player.centerx - WIDTH // 2, len(MAP[0]) * TILE - WIDTH)),
            max(0, min(player.centery - HEIGHT // 2, len(MAP) * TILE - HEIGHT)),
        )
        if slime_hp > 0:
            chase(slime, player)
            if player.colliderect(slime) and hurt_cooldown == 0:
                hp -= 10
                hurt_cooldown = 60
        hurt_cooldown = max(0, hurt_cooldown - 1)
        swing = max(0, swing - 1)
        if potion and player.colliderect(potion):
            hp = min(100, hp + 40)
            potion = None
        draw_map(screen, cam)
        pygame.draw.rect(screen, (240, 200, 80), player.move(-cam.x, -cam.y), border_radius=6)
        pygame.draw.circle(screen, (60, 60, 60), (player.centerx - cam.x, player.top + 8 - cam.y), 5)
        if potion:
            pygame.draw.rect(screen, (220, 60, 80), potion.move(-cam.x, -cam.y), border_radius=5)
            pygame.draw.rect(screen, (255, 255, 255), potion.move(-cam.x + 8, -cam.y + 3).inflate(-14, -8))
        if slime_hp > 0:
            pygame.draw.ellipse(screen, (90, 200, 120), slime.move(-cam.x, -cam.y))
        if slime_hp > 0:
            pygame.draw.circle(screen, (30, 80, 40), (slime.centerx - 5 - cam.x, slime.centery - cam.y), 3)
            pygame.draw.circle(screen, (30, 80, 40), (slime.centerx + 5 - cam.x, slime.centery - cam.y), 3)
        if swing:
            pygame.draw.arc(screen, (255, 255, 255), player.inflate(44, 44).move(-cam.x, -cam.y), 0, 3.14, 4)
        pygame.draw.rect(screen, (90, 120, 220), npc.move(-cam.x, -cam.y), border_radius=6)
        pygame.draw.circle(screen, (240, 210, 180), (npc.centerx - cam.x, npc.top + 8 - cam.y), 5)
        if player.inflate(48, 48).colliderect(npc) and not dialog:
            screen.blit(font.render("Tekan E untuk bicara", True, (255, 255, 255)), (WIDTH // 2 - 90, HEIGHT - 70))
        if dialog:
            pygame.draw.rect(screen, (20, 20, 30), (40, HEIGHT - 110, WIDTH - 80, 80), border_radius=10)
            screen.blit(font.render("Penjaga Desa:", True, (255, 220, 120)), (60, HEIGHT - 96))
            screen.blit(font.render("Slime hijau mengganggu desa. Kalahkan dia, hati-hati!", True, (255, 255, 255)), (60, HEIGHT - 64))
        pygame.draw.rect(screen, (40, 40, 40), (16, 16, 204, 22))
        pygame.draw.rect(screen, (220, 60, 60), (18, 18, hp * 2, 18))
        screen.blit(font.render(f"HP {hp}", True, (255, 255, 255)), (16, 42))
        pygame.display.flip()
        clock.tick(FPS)
        frames += 1
        if shot and frames >= 5:
            pygame.image.save(screen, shot)
            running = False
    pygame.quit()


if __name__ == "__main__":
    main()
