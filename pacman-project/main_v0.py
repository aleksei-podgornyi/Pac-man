import pygame
from settings import *

pygame.init()

screen = pygame.display.set_mode((SCREEN_W, SCREEN_H))
pygame.display.set_caption("Pac-Man")
clock = pygame.time.Clock()
running = True

# --- TODO: загрузка изображений (Surface) ---
import os

def load_image(name, with_alpha=True):
    path = os.path.join(ASSETS_DIR, name)
    img = pygame.image.load(path)
    return img.convert_alpha() if with_alpha else img.convert()

#pacman_img = load_image("pacman.png", with_alpha=True)
pacman_frames = [
    load_image("pacman_1.png", with_alpha=True),
    load_image("pacman_2.png", with_alpha=True),
    load_image("pacman_3.png", with_alpha=True),
]

wall_img = load_image("wall.png", with_alpha=True)
pellet_img = load_image("pellet.png", with_alpha=True)
floor_img = load_image("floor.png", with_alpha=False)

#pacman_img = pygame.transform.scale(pacman_img, (TILE, TILE)) - ЭТО БОЛЬШЕ НЕ НУЖНО
pacman_frames = [pygame.transform.scale(img, (TILE, TILE)) for img in pacman_frames]

wall_img = pygame.transform.scale(wall_img, (TILE, TILE))

pellet_size = TILE // 4
pellet_img = pygame.transform.scale(pellet_img, (pellet_size, pellet_size))

DIR_LEFT  = (-1, 0)
DIR_RIGHT = (1, 0)
DIR_UP    = (0, -1)
DIR_DOWN  = (0, 1)
DIR_STOP  = (0, 0)


class Wall(pygame.sprite.Sprite):
    def __init__(self, x, y, image):
        super().__init__()
        self.image = image
        self.rect = self.image.get_rect(topleft=(x, y))
class Pellet(pygame.sprite.Sprite):
    def __init__(self, x, y, image, tile):
        super().__init__()
        self.image = image
        # кладём точку в центр клетки
        self.rect = self.image.get_rect(center=(x + tile // 2, y + tile // 2))
'''class Player(pygame.sprite.Sprite):
    def __init__(self, x, y, image):
        super().__init__()
        self.image = image
        self.rect = self.image.get_rect(topleft=(x, y))'''
'''class Player(pygame.sprite.Sprite):
    def __init__(self, x, y, frames):
        super().__init__()
        self.frames = frames
        self.frame_index = 0

        self.image = self.frames[self.frame_index]
        self.rect = self.image.get_rect(topleft=(x, y))

        # настройки анимации
        self.anim_timer = 0.0
        self.anim_delay = 0.10  # секунды между кадрами (0.10 = 10 кадров/сек)

    def update(self, dt):
        # копим время
        self.anim_timer += dt

        # если прошло достаточно времени — переключаем кадр
        if self.anim_timer >= self.anim_delay:
            self.anim_timer -= self.anim_delay
            self.frame_index += 1
            if self.frame_index >= len(self.frames):
                self.frame_index = 0

            # обновляем картинку (image), rect оставляем на месте
            old_topleft = self.rect.topleft
            self.image = self.frames[self.frame_index]
            self.rect = self.image.get_rect(topleft=old_topleft)'''
class Player(pygame.sprite.Sprite):
    def __init__(self, x, y, frames, speed, tile):
        super().__init__()
        self.frames = frames
        self.frame_index = 0
        self.image = self.frames[self.frame_index]
        self.rect = self.image.get_rect(topleft=(x, y))

        self.tile = tile
        self.speed = speed  # px/s

        # движение
        self.dir = DIR_STOP
        self.next_dir = DIR_STOP

        # позиция как float (для точного движения)
        self.pos_x = float(self.rect.x)
        self.pos_y = float(self.rect.y)

        # анимация
        self.anim_timer = 0.0
        self.anim_delay = 0.10

        # допуск для выравнивания к сетке (в пикселях)
        self.snap = 3

    def set_next_dir(self, d):
        self.next_dir = d

    def _cell_coords(self):
        cx = self.rect.left // self.tile
        cy = self.rect.top // self.tile
        return cx, cy

    def _can_move(self, walls, d, level):
        """Можно ли двигаться в направлении d с учётом границ level и стен в walls."""
        if d == DIR_STOP:
            return False

        cx, cy = self._cell_coords()
        nx = cx + d[0]
        ny = cy + d[1]

        # границы карты => нельзя
        if ny < 0 or ny >= len(level):
            return False
        if nx < 0 or nx >= len(level[ny]):
            return False

        # если в карте — стена, то нельзя
        if level[ny][nx] == "#":
            return False

        # (необязательно) дополнительно можно проверить walls на случай несоответствия map<->sprites
        next_cell_rect = pygame.Rect(nx * self.tile, ny * self.tile, self.tile, self.tile)
        for w in walls:
            if w.rect.colliderect(next_cell_rect):
                return False

        return True

    def _close_to_grid(self):
        lx = self.rect.left % self.tile
        ty = self.rect.top % self.tile
        return (lx <= self.snap or lx >= self.tile - self.snap) and (ty <= self.snap or ty >= self.tile - self.snap)

    def _snap_to_grid(self):
        # округляем к ближайшей сетке и синхронизируем pos_x/pos_y
        self.rect.left = round(self.rect.left / self.tile) * self.tile
        self.rect.top  = round(self.rect.top  / self.tile) * self.tile
        self.pos_x = float(self.rect.left)
        self.pos_y = float(self.rect.top)

    def _animate(self, dt):
        self.anim_timer += dt
        if self.anim_timer >= self.anim_delay:
            self.anim_timer -= self.anim_delay
            self.frame_index = (self.frame_index + 1) % len(self.frames)
            old_topleft = self.rect.topleft
            self.image = self.frames[self.frame_index]
            self.rect = self.image.get_rect(topleft=old_topleft)

    def update(self, dt, walls, level):
        # если близко к сетке — позволяем менять направление и подщёлкиваем к сетке
        if self._close_to_grid():
            self._snap_to_grid()

            if self._can_move(walls, self.next_dir, level):
                self.dir = self.next_dir

            if not self._can_move(walls, self.dir, level):
                self.dir = DIR_STOP

        # движение по float-позиции (плавно, без int(...)
        self.pos_x += self.dir[0] * self.speed * dt
        self.pos_y += self.dir[1] * self.speed * dt

        # обновляем rect
        self.rect.x = round(self.pos_x)
        self.rect.y = round(self.pos_y)

        # анимация только когда движемся
        if self.dir != DIR_STOP:
            self._animate(dt)





def load_level(path):
    with open(path, "r", encoding="utf-8") as f:
        lines = [line.rstrip("\n") for line in f]
    return lines

level = load_level(LEVEL1_PATH)


pacman_cell_x, pacman_cell_y = 1, 1  # запасной вариант

for y in range(len(level)):
    for x in range(len(level[y])):
        if level[y][x] == "P":
            pacman_cell_x, pacman_cell_y = x, y

walls = pygame.sprite.Group()
pellets = pygame.sprite.Group()
all_sprites = pygame.sprite.Group()

def build_level(level_lines, tile, wall_img, pellet_img):
    walls = pygame.sprite.Group()
    pellets = pygame.sprite.Group()
    all_sprites = pygame.sprite.Group()

    player_cell = None

    for y in range(len(level_lines)):
        for x in range(len(level_lines[y])):
            cell = level_lines[y][x]
            px = x * tile
            py = y * tile

            if cell == "#":
                w = Wall(px, py, wall_img)
                walls.add(w)
                all_sprites.add(w)

            elif cell == ".":
                p = Pellet(px, py, pellet_img, tile)
                pellets.add(p)
                all_sprites.add(p)

            elif cell == "P":
                player_cell = (x, y)

    return walls, pellets, all_sprites, player_cell

walls, pellets, all_sprites, player_cell = build_level(level, TILE, wall_img, pellet_img)

# создаём игрока
if player_cell is None:
    player_cell = (1, 1)

#player = Player(player_cell[0] * TILE, player_cell[1] * TILE, pacman_img) - ЭТО БОЛЬШЕ НЕ НУЖНО
#player = Player(player_cell[0] * TILE, player_cell[1] * TILE, pacman_frames) - ЭТО ТОЖЕ БОЛЬШЕ НЕ НУЖНО
player = Player(player_cell[0] * TILE, player_cell[1] * TILE, pacman_frames, 220.0, TILE)


all_sprites.add(player)

while running:
    # --- EVENTS ---
    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            running = False
    
        if event.type == pygame.KEYDOWN:
            if event.key == pygame.K_LEFT:
                player.set_next_dir(DIR_LEFT)
            elif event.key == pygame.K_RIGHT:
                player.set_next_dir(DIR_RIGHT)
            elif event.key == pygame.K_UP:
                player.set_next_dir(DIR_UP)
            elif event.key == pygame.K_DOWN:
                player.set_next_dir(DIR_DOWN)

    # --- UPDATE ---
    # (пока нет движения, только рисуем)
    dt = clock.tick(FPS) / 1000
    #all_sprites.update(dt)
    player.update(dt, walls, level)


    # --- RENDER ---
    screen.fill(BG_COLOR)
    all_sprites.draw(screen)


    pygame.display.flip()

pygame.quit()
