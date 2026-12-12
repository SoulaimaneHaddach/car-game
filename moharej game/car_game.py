import os
import pygame
from pygame.locals import *
import random
import tkinter as tk

# folder that holds the images, so the game runs from any working directory
IMAGE_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'images')

def play():
    pygame.init()

    # create the window
    width = 500
    height = 500
    screen_size = (width, height)
    screen = pygame.display.set_mode(screen_size)
    pygame.display.set_caption('Car Game')


    # colors
    gray = (100, 100, 100)
    green = (76, 208, 56)
    red = (200, 0, 0)
    white = (255, 255, 255)
    yellow = (255, 232, 0)

    # road and marker sizes
    road_width = 300
    marker_width = 10
    marker_height = 50

    # lane coordinates
    left_lane = 150
    center_lane = 250
    right_lane = 350
    lanes = [left_lane, center_lane, right_lane]

    # road and edge markers
    road = (100, 0, road_width, height)
    left_edge_marker = (95, 0, marker_width, height)
    right_edge_marker = (395, 0, marker_width, height)

    # for animating movement of the lane markers
    lane_marker_move_y = 0

    # player's starting coordinates
    player_x = 250
    player_y = 400

    # frame settings
    clock = pygame.time.Clock()
    fps = 60
    # speeds below are tuned in pixels per frame at 120 FPS; movement is scaled
    # by the real frame time so the game runs at the same pace at any frame rate
    base_fps = 120
    max_frame_time = 0.05  # cap so a hiccup (e.g. dragging the window) can't teleport cars
    gameover_fps = 30  # the game over screen doesn't need a high frame rate

    # game settings
    gameover = False
    speed = 2
    score = 0

    class Vehicle(pygame.sprite.Sprite):
        
        def __init__(self, image, x, y):
            pygame.sprite.Sprite.__init__(self)
            
            # images are already scaled to lane size when they are loaded
            self.image = image
            
            self.rect = self.image.get_rect()
            self.rect.center = [x, y]
            
            # keep the exact vertical position as a float for smooth time-based movement
            self.y = float(self.rect.y)
            
    class PlayerVehicle(Vehicle):
        
        def __init__(self, x, y):
            image = load_vehicle_image('car.png')
            super().__init__(image, x, y)
            
    def load_vehicle_image(filename):
        # load once, convert for fast blitting, and scale so it's not wider than the lane
        image = pygame.image.load(os.path.join(IMAGE_DIR, filename)).convert_alpha()
        image_scale = 45 / image.get_rect().width
        new_width = round(image.get_rect().width * image_scale)
        new_height = round(image.get_rect().height * image_scale)
        return pygame.transform.scale(image, (new_width, new_height))

    # draw the static scenery (grass, road, edge markers) once
    background = pygame.Surface(screen_size).convert()
    background.fill(green)
    pygame.draw.rect(background, gray, road)
    pygame.draw.rect(background, yellow, left_edge_marker)
    pygame.draw.rect(background, yellow, right_edge_marker)

    # fonts and fixed text are created once instead of every frame
    font = pygame.font.Font(pygame.font.get_default_font(), 16)
    gameover_text = font.render('Game over. Play again? (Enter Y or N)', True, white)
    gameover_text_rect = gameover_text.get_rect(center=(width / 2, 100))

    def render_score(value):
        text = font.render('Score: ' + str(value), True, white)
        return text, text.get_rect(center=(50, 400))

    # sprite groups
    player_group = pygame.sprite.Group()
    vehicle_group = pygame.sprite.Group()

    # create the player's car
    player = PlayerVehicle(player_x, player_y)
    player_group.add(player)

    # load the vehicle images
    image_filenames = ['pickup_truck.png', 'semi_trailer.png', 'taxi.png', 'van.png']
    vehicle_images = [load_vehicle_image(f) for f in image_filenames]
        
    # load the crash image
    crash = pygame.image.load(os.path.join(IMAGE_DIR, 'crash.png')).convert_alpha()
    crash_rect = crash.get_rect()

    # score text is only re-rendered when the score changes
    score_text, score_text_rect = render_score(score)
    rendered_score = score

    # game loop
    running = True
    while running:
        
        frame_time = min(clock.tick(fps) / 1000, max_frame_time)
        frame_scale = frame_time * base_fps
        
        for event in pygame.event.get():
            if event.type == QUIT:
                running = False
                
            # move the player's car using the left/right arrow keys
            if event.type == KEYDOWN:
                
                if event.key == K_LEFT and player.rect.center[0] > left_lane:
                    player.rect.x -= 100
                elif event.key == K_RIGHT and player.rect.center[0] < right_lane:
                    player.rect.x += 100
                    
                # check if there's a side swipe collision after changing lanes
                for vehicle in vehicle_group:
                    if pygame.sprite.collide_rect(player, vehicle):
                        
                        gameover = True
                        
                        # place the player's car next to other vehicle
                        # and determine where to position the crash image
                        if event.key == K_LEFT:
                            player.rect.left = vehicle.rect.right
                            crash_rect.center = [player.rect.left, (player.rect.center[1] + vehicle.rect.center[1]) / 2]
                        elif event.key == K_RIGHT:
                            player.rect.right = vehicle.rect.left
                            crash_rect.center = [player.rect.right, (player.rect.center[1] + vehicle.rect.center[1]) / 2]
                
                
        # draw the grass, road and edge markers
        screen.blit(background, (0, 0))
        
        # draw the lane markers
        lane_marker_move_y += speed * 2 * frame_scale
        if lane_marker_move_y >= marker_height * 2:
            lane_marker_move_y -= marker_height * 2
        for y in range(marker_height * -2, height, marker_height * 2):
            pygame.draw.rect(screen, white, (left_lane + 45, y + lane_marker_move_y, marker_width, marker_height))
            pygame.draw.rect(screen, white, (center_lane + 45, y + lane_marker_move_y, marker_width, marker_height))
            
        # draw the player's car
        player_group.draw(screen)
        
        # add a vehicle
        if len(vehicle_group) < 2:
            
            # ensure there's enough gap between vehicles
            add_vehicle = True
            for vehicle in vehicle_group:
                if vehicle.rect.top < vehicle.rect.height * 1.5:
                    add_vehicle = False
                    
            if add_vehicle:
                
                # select a random lane
                lane = random.choice(lanes)
                
                # select a random vehicle image
                image = random.choice(vehicle_images)
                vehicle = Vehicle(image, lane, height / -2)
                vehicle_group.add(vehicle)
        
        # make the vehicles move
        for vehicle in vehicle_group:
            vehicle.y += speed * frame_scale
            vehicle.rect.y = round(vehicle.y)
            
            # remove vehicle once it goes off screen
            if vehicle.rect.top >= height:
                vehicle.kill()
                
                # add to score
                score += 1
                
                # speed up the game after passing 5 vehicles
                if score > 0 and score % 5 == 0:
                    speed += 1
        
        # draw the vehicles
        vehicle_group.draw(screen)
        
        # display the score
        if score != rendered_score:
            score_text, score_text_rect = render_score(score)
            rendered_score = score
        screen.blit(score_text, score_text_rect)
        
        # check if there's a head on collision
        if pygame.sprite.spritecollide(player, vehicle_group, True):
            gameover = True
            crash_rect.center = [player.rect.center[0], player.rect.top]
                
        # display game over
        if gameover:
            screen.blit(crash, crash_rect)
            
            pygame.draw.rect(screen, red, (0, 50, width, 100))
            
            screen.blit(gameover_text, gameover_text_rect)
                
        pygame.display.update()

        # wait for user's input to play again or exit
        while gameover:
            
            clock.tick(gameover_fps)
            
            for event in pygame.event.get():
                
                if event.type == QUIT:
                    gameover = False
                    running = False
                    
                # get the user's input (y or n)
                if event.type == KEYDOWN:
                    if event.key == K_y:
                        # reset the game
                        gameover = False
                        speed = 2
                        score = 0
                        vehicle_group.empty()
                        player.rect.center = [player_x, player_y]
                    elif event.key == K_n:
                        # exit the loops
                        gameover = False
                        running = False

    pygame.quit()


if __name__ == '__main__':
    home = tk.Tk()
    bouton = tk.Button(home, text="play", command=play)
    bouton.pack()

    home.mainloop()

