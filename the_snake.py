"""Модуль the_snake.py — реализация игры «Змейка» на Pygame."""

from random import choice
import json
import os

import pygame

# --- Константы поля ---
SCREEN_WIDTH, SCREEN_HEIGHT = 640, 480
GRID_SIZE = 20
GRID_WIDTH = SCREEN_WIDTH // GRID_SIZE
GRID_HEIGHT = SCREEN_HEIGHT // GRID_SIZE

# Центр экрана (вычисляется один раз)
CENTER_POSITION = (SCREEN_WIDTH // 2, SCREEN_HEIGHT // 2)

# Все ячейки поля — для быстрой генерации свободного яблока
ALL_CELLS = {
    (x * GRID_SIZE, y * GRID_SIZE)
    for x in range(GRID_WIDTH)
    for y in range(GRID_HEIGHT)
}

# Направления движения (dx, dy)
UP = (0, -1)
DOWN = (0, 1)
LEFT = (-1, 0)
RIGHT = (1, 0)

# Цвета (RGB)
BOARD_BACKGROUND_COLOR = (0, 0, 0)
BORDER_COLOR = (93, 216, 228)
APPLE_COLOR = (255, 0, 0)
SNAKE_COLOR = (0, 255, 0)

# Скорость игры (FPS)
SPEED = 20

# Файл сохранения рекорда
RECORD_FILE = 'snake_record.json'

# Словарь допустимых поворотов: (клавиша, текущее_направление) → новое_направление
# Только повороты на 90°, разворот на 180° запрещён
KEY_DIRECTION_MAP = {
    (pygame.K_UP, LEFT): UP,
    (pygame.K_UP, RIGHT): UP,
    (pygame.K_DOWN, LEFT): DOWN,
    (pygame.K_DOWN, RIGHT): DOWN,
    (pygame.K_LEFT, UP): LEFT,
    (pygame.K_LEFT, DOWN): LEFT,
    (pygame.K_RIGHT, UP): RIGHT,
    (pygame.K_RIGHT, DOWN): RIGHT,
}

# Инициализация окна Pygame
screen = pygame.display.set_mode((SCREEN_WIDTH, SCREEN_HEIGHT), 0, 32)
pygame.display.set_caption('Змейка')
clock = pygame.time.Clock()


class GameObject:
    """Базовый класс игровых объектов. Хранит позицию и цвет."""

    def __init__(self, position=CENTER_POSITION, body_color=None):
        """Конструктор. Параметры по умолчанию нужны для тестов."""
        self.position = position
        self.body_color = body_color

    def draw(self):
        """Абстрактный метод отрисовки — переопределяется в наследниках."""
        pass

    def draw_cell(self, position, color):
        """Отрисовывает одну ячейку заданного цвета с рамкой."""
        rect = pygame.Rect(position, (GRID_SIZE, GRID_SIZE))
        pygame.draw.rect(screen, color, rect)
        pygame.draw.rect(screen, BORDER_COLOR, rect, 1)


class Apple(GameObject):
    """Класс яблока. Генерируется в случайной свободной клетке."""

    def __init__(self):
        """Создаёт красное яблоко в случайной позиции."""
        self.body_color = APPLE_COLOR
        super().__init__(body_color=self.body_color)
        self.randomize_position()

    def randomize_position(self, snake_positions=None):
        """Размещает яблоко в случайной клетке, не занятой змейкой."""
        occupied = set(snake_positions) if snake_positions else set()
        free_cells = tuple(ALL_CELLS - occupied)
        if free_cells:
            self.position = choice(free_cells)

    def draw(self):
        """Отрисовывает яблоко."""
        self.draw_cell(self.position, self.body_color)


class Snake(GameObject):
    """Класс змейки. Управляет движением, ростом и сбросом."""

    def __init__(self):
        """Создаёт зелёную змейку в центре экрана."""
        self.body_color = SNAKE_COLOR
        super().__init__(position=CENTER_POSITION, body_color=self.body_color)
        self.reset()

    def reset(self):
        """Сбрасывает змейку к начальному состоянию (длина 1, центр, случайное направление)."""
        self.length = 1
        self.positions = [CENTER_POSITION]
        self.position = CENTER_POSITION
        self.direction = choice([UP, DOWN, LEFT, RIGHT])
        self.next_direction = None
        self.last = None

    def update_direction(self):
        """Применяет отложенное направление (next_direction → direction)."""
        if self.next_direction:
            self.direction = self.next_direction
            self.next_direction = None

    def get_head_position(self):
        """Возвращает координаты головы (первый элемент списка positions)."""
        return self.positions[0]

    def move(self):
        """Двигает змейку на одну клетку. Проход сквозь стены — через оператор %."""
        head = self.get_head_position()
        dx, dy = self.direction
        new_head = (
            (head[0] + dx * GRID_SIZE) % SCREEN_WIDTH,
            (head[1] + dy * GRID_SIZE) % SCREEN_HEIGHT
        )

        # Самоукус возможен только у змейки длиной > 3
        if self.length > 3 and new_head in self.positions:
            self.reset()
        else:
            self.positions.insert(0, new_head)
            if len(self.positions) > self.length:
                self.last = self.positions.pop()
            else:
                self.last = None

    def draw(self):
        """Отрисовывает все сегменты змейки."""
        for position in self.positions:
            self.draw_cell(position, self.body_color)


def handle_keys(game_object):
    """Обрабатывает события клавиатуры: ESC — выход, стрелки — поворот."""
    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            pygame.quit()
            raise SystemExit
        elif event.type == pygame.KEYDOWN:
            if event.key == pygame.K_ESCAPE:
                pygame.quit()
                raise SystemExit
            # Поиск нового направления в словаре (O(1))
            new_direction = KEY_DIRECTION_MAP.get(
                (event.key, game_object.direction),
                game_object.direction
            )
            if new_direction != game_object.direction:
                game_object.next_direction = new_direction


def load_record():
    """Загружает рекорд из JSON-файла. Возвращает 1, если файла нет."""
    if os.path.exists(RECORD_FILE):
        try:
            with open(RECORD_FILE, 'r', encoding='utf-8') as file:
                return json.load(file).get('record', 1)
        except (json.JSONDecodeError, IOError):
            pass
    return 1


def save_record(record):
    """Сохраняет рекорд в JSON-файл."""
    try:
        with open(RECORD_FILE, 'w', encoding='utf-8') as file:
            json.dump({'record': record}, file)
    except IOError:
        pass


def main():
    """Основной игровой цикл: ввод → обновление → отрисовка."""
    pygame.init()

    snake = Snake()
    apple = Apple()
    apple.randomize_position(snake.positions)

    record = load_record()

    while True:
        clock.tick(SPEED)

        handle_keys(snake)
        snake.update_direction()
        snake.move()

        # Проверка поедания яблока
        if snake.get_head_position() == apple.position:
            snake.length += 1
            if snake.length > record:
                record = snake.length
                save_record(record)
            apple.randomize_position(snake.positions)

        # Обновление заголовка окна
        pygame.display.set_caption(
            f'Змейка | Рекорд: {record} | Текущий размер: {snake.length}'
        )

        # Очистка экрана и отрисовка
        screen.fill(BOARD_BACKGROUND_COLOR)
        snake.draw()
        apple.draw()
        pygame.display.update()


if __name__ == '__main__':
    main()