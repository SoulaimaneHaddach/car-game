import os
import random

import pygame

GAME_DIR = os.path.dirname(os.path.abspath(__file__))
IMAGE_DIR = os.path.join(GAME_DIR, 'images')
HIGH_SCORE_FILE = os.path.join(GAME_DIR, 'highscore.txt')

WIDTH = 500
HEIGHT = 500

GRAY = (100, 100, 100)
GREEN = (76, 208, 56)
DARK_GREEN = (60, 180, 44)
RED = (200, 0, 0)
BRIGHT_RED = (230, 30, 30)
WHITE = (255, 255, 255)
BLACK = (0, 0, 0)
YELLOW = (255, 232, 0)

ROAD = (100, 0, 300, HEIGHT)
LEFT_EDGE = (95, 0, 10, HEIGHT)
RIGHT_EDGE = (395, 0, 10, HEIGHT)
LANES = [150, 250, 350]
MARKER_WIDTH = 10
MARKER_HEIGHT = 50
STRIPE_HEIGHT = 40

PLAYER_START = (250, 400)

FPS = 120
BASE_FPS = 120
GAMEOVER_FPS = 30
MAX_FRAME_TIME = 0.05

START_SPEED = 3
SPEED_PER_POINT = 0.2
MAX_SPEED = 10
SPEED_EASING = 1.5
LANE_CHANGE_SPEED = 900

MAX_VEHICLES = 3
VEHICLE_GAP = 2
VEHICLE_WIDTH = 55
VEHICLE_FILES = ['pickup_truck.png', 'semi_trailer.png', 'taxi.png', 'van.png']


def load_high_score():
    try:
        with open(HIGH_SCORE_FILE) as f:
            return int(f.read().strip())
    except (OSError, ValueError):
        return 0


def save_high_score(value):
    try:
        with open(HIGH_SCORE_FILE, 'w') as f:
            f.write(str(value))
    except OSError:
        pass


def load_image(filename):
    return pygame.image.load(os.path.join(IMAGE_DIR, filename)).convert_alpha()


def load_vehicle_image(filename):
    image = load_image(filename)
    scale = VEHICLE_WIDTH / image.get_width()
    size = (round(image.get_width() * scale), round(image.get_height() * scale))
    return pygame.transform.scale(image, size)


def make_font(size):
    return pygame.font.Font(pygame.font.get_default_font(), size)


def render_text(font, message, center):
    surface = font.render(message, True, WHITE)
    return surface, surface.get_rect(center=center)


class Vehicle(pygame.sprite.Sprite):

    def __init__(self, image, x, y):
        super().__init__()
        self.image = image
        self.rect = image.get_rect()
        self.rect.center = [x, y]
        self.x = float(self.rect.centerx)
        self.y = float(self.rect.y)


def make_background():
    background = pygame.Surface((WIDTH, HEIGHT)).convert()
    background.fill(GREEN)
    pygame.draw.rect(background, GRAY, ROAD)
    pygame.draw.rect(background, YELLOW, LEFT_EDGE)
    pygame.draw.rect(background, YELLOW, RIGHT_EDGE)
    return background


def draw_road(screen, background, scroll):
    screen.blit(background, (0, 0))

    grass_y = scroll % (STRIPE_HEIGHT * 2)
    right_grass_x = RIGHT_EDGE[0] + RIGHT_EDGE[2]
    for y in range(-STRIPE_HEIGHT * 2, HEIGHT, STRIPE_HEIGHT * 2):
        pygame.draw.rect(screen, DARK_GREEN, (0, y + grass_y, LEFT_EDGE[0], STRIPE_HEIGHT))
        pygame.draw.rect(screen, DARK_GREEN, (right_grass_x, y + grass_y, WIDTH - right_grass_x, STRIPE_HEIGHT))

    marker_y = scroll % (MARKER_HEIGHT * 2)
    for y in range(-MARKER_HEIGHT * 2, HEIGHT, MARKER_HEIGHT * 2):
        for lane in LANES[:-1]:
            pygame.draw.rect(screen, WHITE, (lane + 45, y + marker_y, MARKER_WIDTH, MARKER_HEIGHT))


def slide_to_lane(player, target_x, step):
    if abs(target_x - player.x) <= step:
        player.x = target_x
        steering = 0
    else:
        steering = 1 if target_x > player.x else -1
        player.x += steering * step
    player.rect.centerx = round(player.x)
    return steering


def place_crash(player, vehicle, steering, crash_rect):
    side_hit = (steering > 0 and vehicle.rect.centerx > player.rect.centerx) or \
               (steering < 0 and vehicle.rect.centerx < player.rect.centerx)
    middle_y = (player.rect.centery + vehicle.rect.centery) / 2

    if side_hit and steering > 0:
        player.rect.right = vehicle.rect.left
        crash_rect.center = [player.rect.right, middle_y]
    elif side_hit:
        player.rect.left = vehicle.rect.right
        crash_rect.center = [player.rect.left, middle_y]
    else:
        vehicle.kill()
        crash_rect.center = [player.rect.centerx, player.rect.top]


def start_screen(screen, clock, background, player_group, high_score):
    title_font = make_font(48)
    small_font = make_font(16)

    title, title_rect = render_text(title_font, 'Car Game', (WIDTH / 2, 120))
    shadow = title_font.render('Car Game', True, BLACK)
    best, best_rect = render_text(small_font, f'Best: {high_score}', (WIDTH / 2, 175))
    hint, hint_rect = render_text(small_font, 'Press Enter or Space to play', (WIDTH / 2, 300))

    button = pygame.Rect(0, 0, 160, 50)
    button.center = (WIDTH / 2, 245)
    label, label_rect = render_text(make_font(24), 'PLAY', button.center)

    panel = pygame.Surface((260, 260), pygame.SRCALPHA)
    panel.fill((0, 0, 0, 140))
    panel_rect = panel.get_rect(center=(WIDTH / 2, 205))

    scroll = 0
    while True:
        frame_time = min(clock.tick(FPS) / 1000, MAX_FRAME_TIME)

        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                return False
            if event.type == pygame.KEYDOWN:
                if event.key in (pygame.K_RETURN, pygame.K_KP_ENTER, pygame.K_SPACE):
                    return True
                if event.key == pygame.K_ESCAPE:
                    return False
            if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1 and button.collidepoint(event.pos):
                return True

        scroll += START_SPEED * 2 * frame_time * BASE_FPS
        draw_road(screen, background, scroll)
        player_group.draw(screen)

        screen.blit(panel, panel_rect)
        screen.blit(shadow, title_rect.move(3, 3))
        screen.blit(title, title_rect)
        screen.blit(best, best_rect)
        button_color = BRIGHT_RED if button.collidepoint(pygame.mouse.get_pos()) else RED
        pygame.draw.rect(screen, button_color, button, border_radius=10)
        pygame.draw.rect(screen, WHITE, button, 2, border_radius=10)
        screen.blit(label, label_rect)
        screen.blit(hint, hint_rect)
        pygame.display.update()


def wait_for_restart(clock):
    while True:
        clock.tick(GAMEOVER_FPS)
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                return False
            if event.type == pygame.KEYDOWN:
                if event.key == pygame.K_y:
                    return True
                if event.key == pygame.K_n:
                    return False


def play():
    pygame.init()
    screen = pygame.display.set_mode((WIDTH, HEIGHT))
    pygame.display.set_caption('Car Game')
    clock = pygame.time.Clock()

    background = make_background()
    font = make_font(16)
    vehicle_images = [load_vehicle_image(name) for name in VEHICLE_FILES]
    crash_image = load_image('crash.png')
    crash_rect = crash_image.get_rect()
    gameover_text = render_text(font, 'Game over. Play again? (Enter Y or N)', (WIDTH / 2, 85))

    player = Vehicle(load_vehicle_image('car.png'), *PLAYER_START)
    player_group = pygame.sprite.Group(player)
    vehicles = pygame.sprite.Group()

    high_score = load_high_score()

    if not start_screen(screen, clock, background, player_group, high_score):
        pygame.quit()
        return
    clock.tick()

    speed = START_SPEED
    score = 0
    player_lane = LANES.index(PLAYER_START[0])
    scroll = 0
    score_text = render_text(font, f'Score: {score}', (50, 400))
    shown_score = score
    best_text = render_text(font, f'Best: {high_score}', (50, 425))

    running = True
    while running:
        frame_time = min(clock.tick(FPS) / 1000, MAX_FRAME_TIME)
        frame_scale = frame_time * BASE_FPS

        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
            if event.type == pygame.KEYDOWN:
                if event.key == pygame.K_LEFT and player_lane > 0:
                    player_lane -= 1
                elif event.key == pygame.K_RIGHT and player_lane < len(LANES) - 1:
                    player_lane += 1

        target_speed = min(START_SPEED + score * SPEED_PER_POINT, MAX_SPEED)
        speed += (target_speed - speed) * min(1, SPEED_EASING * frame_time)

        steering = slide_to_lane(player, LANES[player_lane], LANE_CHANGE_SPEED * frame_time)

        scroll += speed * 2 * frame_scale
        draw_road(screen, background, scroll)
        player_group.draw(screen)

        has_room = all(v.rect.top >= v.rect.height * VEHICLE_GAP for v in vehicles)
        if len(vehicles) < MAX_VEHICLES and has_room:
            lane = random.choice(LANES)
            image = random.choice(vehicle_images)
            vehicles.add(Vehicle(image, lane, -image.get_height() / 2))

        for vehicle in vehicles:
            vehicle.y += speed * frame_scale
            vehicle.rect.y = round(vehicle.y)
            if vehicle.rect.top >= HEIGHT:
                vehicle.kill()
                score += 1

        vehicles.draw(screen)

        if score != shown_score:
            score_text = render_text(font, f'Score: {score}', (50, 400))
            shown_score = score
        screen.blit(*score_text)
        screen.blit(*best_text)

        crashed_into = pygame.sprite.spritecollideany(player, vehicles)
        if crashed_into:
            place_crash(player, crashed_into, steering, crash_rect)

            if score > high_score:
                high_score = score
                save_high_score(high_score)
                best_text = render_text(font, f'Best: {high_score}', (50, 425))
                result = f'New high score: {score}!'
            else:
                result = f'Score: {score}    Best: {high_score}'

            screen.blit(crash_image, crash_rect)
            pygame.draw.rect(screen, RED, (0, 50, WIDTH, 100))
            screen.blit(*gameover_text)
            screen.blit(*render_text(font, result, (WIDTH / 2, 115)))

        pygame.display.update()

        if crashed_into:
            if wait_for_restart(clock):
                speed = START_SPEED
                score = 0
                vehicles.empty()
                player.rect.center = PLAYER_START
                player.x = float(PLAYER_START[0])
                player_lane = LANES.index(PLAYER_START[0])
            else:
                running = False

    pygame.quit()


if __name__ == '__main__':
    play()
