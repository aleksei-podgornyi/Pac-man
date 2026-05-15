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

#pacman_img = pygame.transform.scale(pacman_img, (TILE, TILE)) - ЭТО БОЛЬШЕ НЕ НУЖНО
pacman_frames = [pygame.transform.scale(img, (TILE, TILE)) for img in pacman_frames]

right_frames = pacman_frames  # переименование для ясности

left_frames = [pygame.transform.flip(img, True, False) for img in right_frames]
up_frames = [pygame.transform.rotate(img, 90) for img in right_frames]
down_frames = [pygame.transform.rotate(img, -90) for img in right_frames]

# стоп-кадр (статичный) — берем средний кадр правой анимации
stop_frame = [right_frames[1]]

# организуем словарь анимаций по ключам
pacman_animations = {
    'right': right_frames,
    'left': left_frames,
    'up': up_frames,
    'down': down_frames,
    'stop': stop_frame
}

wall_img = load_image("wall.png", with_alpha=True)
pellet_img = load_image("pellet.png", with_alpha=True)
floor_img = load_image("floor.png", with_alpha=False)

wall_img = pygame.transform.scale(wall_img, (TILE, TILE))

pellet_size = TILE // 4
pellet_img = pygame.transform.scale(pellet_img, (pellet_size, pellet_size))

# после загрузки wall_img и pellet_img
try:
    ghost_img = load_image("ghost.png", with_alpha=True)
except Exception:
    ghost_img = None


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

class Player(pygame.sprite.Sprite):
    def __init__(self, x, y, frames, speed, tile):
        super().__init__()

        self.anim_key = 'right'     # начальная анимация

        self.frames = frames          # теперь это словарь анимаций
        self.frame_index = 0
        self.anim_key = 'right'       # или 'stop', если хочешь начинать с закрытым ртом

        self.image = self.frames[self.anim_key][self.frame_index]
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
        frames = self.frames[self.anim_key]
        if self.anim_timer >= self.anim_delay:
            self.anim_timer -= self.anim_delay
            self.frame_index = (self.frame_index + 1) % len(frames)
            old_topleft = self.rect.topleft
            self.image = frames[self.frame_index]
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

        self._update_anim_key()
        # анимация только когда движемся
        if self.dir != DIR_STOP:
            self._animate(dt)
        


    def _update_anim_key(self):
        if self.dir == DIR_LEFT:
            self.anim_key = 'left'
        elif self.dir == DIR_RIGHT:
            self.anim_key = 'right'
        elif self.dir == DIR_UP:
            self.anim_key = 'up'
        elif self.dir == DIR_DOWN:
            self.anim_key = 'down'
        else:
            self.anim_key = 'stop'
            # принудительно выставляем статичный кадр
            frames = self.frames[self.anim_key]
            self.frame_index = 0
            old_topleft = self.rect.topleft
            self.image = frames[self.frame_index]
            self.rect = self.image.get_rect(topleft=old_topleft)

import random

class Ghost(pygame.sprite.Sprite):
    def __init__(self, x, y, image, speed, tile):
        super().__init__()
        # image можно передать или нарисовать простым кругом
        if image is not None:
            self.image = pygame.transform.scale(image, (tile, tile))
        else:
            # временная замена: рисуем Surface с кругом
            surf = pygame.Surface((tile, tile), pygame.SRCALPHA)
            pygame.draw.circle(surf, (200, 50, 80), (tile//2, tile//2), tile//2)
            self.image = surf

        self.rect = self.image.get_rect(topleft=(x, y))
        self.tile = tile
        self.speed = speed

        # направление движения (dx, dy)
        self.dir = DIR_STOP
        # позиция в float
        self.pos_x = float(self.rect.x)
        self.pos_y = float(self.rect.y)

    def _cell_coords(self):
        return self.rect.left // self.tile, self.rect.top // self.tile

    def _available_directions(self, walls, level):
        """Вернуть список доступных направлений из текущей клетки (по level)."""
        dirs = []
        cx, cy = self._cell_coords()

        for d in (DIR_LEFT, DIR_RIGHT, DIR_UP, DIR_DOWN):
            nx, ny = cx + d[0], cy + d[1]

            # границы карты => нельзя
            if ny < 0 or ny >= len(level):
                continue
            if nx < 0 or nx >= len(level[ny]):
                continue

            # по карте: стена => нельзя
            if level[ny][nx] == "#":
                continue

            dirs.append(d)

        return dirs

    def update(self, dt, walls, level):
        # Если стоит — выбрать направление случайно из доступных
        cx, cy = self._cell_coords()
        # если на узле (точно на сетке), или если сейчас упёрся в стену — выбираем новое направление
        at_node = (self.rect.left % self.tile == 0) and (self.rect.top % self.tile == 0)

        if at_node:
            choices = self._available_directions(walls, level)

            # запретить разворот: если есть текущее направление, убрать противоположную
            if self.dir != DIR_STOP:
                opposite = (-self.dir[0], -self.dir[1])
                if opposite in choices and len(choices) > 1:
                    choices.remove(opposite)

            if choices:
                self.dir = random.choice(choices)
            else:
                self.dir = DIR_STOP

        # движение
        self.pos_x += self.dir[0] * self.speed * dt
        self.pos_y += self.dir[1] * self.speed * dt
        self.rect.x = round(self.pos_x)
        self.rect.y = round(self.pos_y)
        if pygame.sprite.spritecollideany(self, walls):
            # откат на клетку
            self.pos_x = round(self.pos_x / self.tile) * self.tile
            self.pos_y = round(self.pos_y / self.tile) * self.tile
            self.rect.x = int(self.pos_x)
            self.rect.y = int(self.pos_y)
            self.dir = DIR_STOP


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


player = Player(player_cell[0] * TILE, player_cell[1] * TILE, pacman_animations, 220.0, TILE)
all_sprites.add(player)

score = 0
score_per_pellet = 10
font = pygame.font.SysFont(None, 36)
win = False

ghosts = pygame.sprite.Group()

# создаём один или несколько призраков — позиция в пикселях (x*TILE, y*TILE)
# например: ставим призрака рядом с правой частью карты (координаты в клетках)
g1 = Ghost( (MAP_W - 3) * TILE, (MAP_H // 2) * TILE, ghost_img, 140.0, TILE )
ghosts.add(g1)
all_sprites.add(g1)
g2 = Ghost( (MAP_W - 3) * TILE, (MAP_H // 2) * TILE, ghost_img, 140.0, TILE )
ghosts.add(g2)
all_sprites.add(g2)
g3 = Ghost( (MAP_W - 3) * TILE, (MAP_H // 2) * TILE, ghost_img, 140.0, TILE )
ghosts.add(g3)
all_sprites.add(g3)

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
    
    player.update(dt, walls, level)

    # Обновляем призраков
    for g in ghosts:
        g.update(dt, walls, level)

        # Проверка столкновений (если пересечение rect) — конец игры
    if pygame.sprite.spritecollideany(player, ghosts):
        # простое поведение: завершаем игру
        running = False
        print("Game Over: caught by ghost")

    if not win:
        eaten = pygame.sprite.spritecollide(player, pellets, dokill=True)
        if eaten:
            score += score_per_pellet * len(eaten)

        # победа, если точек больше нет
        if len(pellets) == 0:
            win = True

    # --- RENDER ---
    screen.fill(BG_COLOR)
    all_sprites.draw(screen)

    score_surf = font.render(f"Score: {score}", True, (255, 255, 255))
    screen.blit(score_surf, (10, 10))

    if win:
        win_surf = font.render("YOU WIN!", True, (255, 220, 80))
        screen.blit(win_surf, (SCREEN_W // 2 - 70, 40))

    pygame.display.flip()

pygame.quit()
