# settings.py
FPS = 60

TILE = 32  # размер клетки в пикселях (32 удобно)

MAP_W = 20  # ширина карты в клетках (как в level1.txt)
MAP_H = 7   # высота карты в клетках

SCREEN_W = MAP_W * TILE
SCREEN_H = MAP_H * TILE

BG_COLOR = (10, 10, 15)

ASSETS_DIR = "assets/images"
LEVEL1_PATH = "levels/level1.txt"

WALL = "#"
PELLET = "."
PLAYER = "P"
EMPTY = " "
