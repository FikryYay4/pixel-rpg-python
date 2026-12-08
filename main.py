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
    "####################",
    "#....T......T......#",
    "#..P...............#",
    "#......####........#",
    "#..T...#..#....T...#",
    "#......#..#........#",
    "#......####....##..#",
    "#..............#...#",
    "#....T.........##..#",
    "#..........T.......#",
    "#..T...............#",
    "#.......####.......#",
    "#.......#..........#",
    "#..T....#....T.....#",
    "####################",
]

COLORS = {
    "grass": (86, 160, 84),
    "grass_dark": (74, 144, 74),
    "wall": (96, 84, 72),
    "wall_top": (122, 106, 90),
    "tree": (38, 102, 52),
    "trunk": (101, 67, 33),
}


def draw_map(screen):
    for row, line in enumerate(MAP):
        for col, cell in enumerate(line):
            x, y = col * TILE, row * TILE
            grass = COLORS["grass"] if (row + col) % 2 == 0 else COLORS["grass_dark"]
            pygame.draw.rect(screen, grass, (x, y, TILE, TILE))
            if cell == "#":
                pygame.draw.rect(screen, COLORS["wall"], (x, y, TILE, TILE))
                pygame.draw.rect(screen, COLORS["wall_top"], (x, y, TILE, 8))
            elif cell == "T":
                pygame.draw.rect(screen, COLORS["trunk"], (x + 13, y + 20, 6, 10))
                pygame.draw.circle(screen, COLORS["tree"], (x + 16, y + 14), 13)


def main():
    pygame.init()
    screen = pygame.display.set_mode((WIDTH, HEIGHT))
    pygame.display.set_caption("Pixel RPG")
    clock = pygame.time.Clock()
    shot = sys.argv[sys.argv.index("--screenshot") + 1] if "--screenshot" in sys.argv else None
    frames = 0
    running = True
    while running:
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
        draw_map(screen)
        pygame.display.flip()
        clock.tick(FPS)
        frames += 1
        if shot and frames >= 5:
            pygame.image.save(screen, shot)
            running = False
    pygame.quit()


if __name__ == "__main__":
    main()
