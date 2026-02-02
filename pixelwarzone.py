# main.py
import sys

import pygame
import os
import random
import csv
import json
import button  # keeps your existing button module
from pathlib import Path

pygame.init()
pygame.mixer.init(frequency=44100, size=-16, channels=2, buffer=512)
# ---------------------------
# CONFIG / SETTINGS
# ---------------------------
SCREEN_WIDTH = 800
SCREEN_HEIGHT = int(SCREEN_WIDTH * 0.8)
FPS = 60

# Add these two lines for the new button dimensions
MENU_BUTTON_WIDTH = 240
MENU_BUTTON_HEIGHT = 70
# ...
IN_GAME_BUTTON_WIDTH = 300  # Adjusted for your new image
IN_GAME_BUTTON_HEIGHT = 100  # Adjusted for your new image
# ...

ROWS = 16
COLS = 300  # Set to 300 for longer levels
TILE_SIZE = SCREEN_HEIGHT // ROWS
TILE_TYPES = 21
MAX_LEVELS = 10  # <-- ### IMPORTANT ### Make sure this matches your last level number!

GRAVITY = 0.75
SCROLL_THRESH = 200

SAVE_FILE = "savegame.json"

# --- Sound effects ---
jump_fx = pygame.mixer.Sound('audio/jump.wav')
jump_fx.set_volume(2)  # 0.0 = mute, 1.0 = max

grenade_fx = pygame.mixer.Sound('audio/grenade.wav')
grenade_fx.set_volume(2)

shot_fx = pygame.mixer.Sound('audio/shot.wav')
shot_fx.set_volume(2)

# --- Background music ---
pygame.mixer.music.load('audio/music2.mp3')
pygame.mixer.music.set_volume(3)  # lower volume so SFX are clear

pygame.mixer.music.play(-1, 0.0, 500)

# ---------------------------
# PYGAME SETUP
# ---------------------------
# Use FULLSCREEN and SCALED flags.
screen = pygame.display.set_mode((SCREEN_WIDTH, SCREEN_HEIGHT), pygame.FULLSCREEN | pygame.SCALED)
pygame.display.set_caption('Shooter (Enhanced)')
clock = pygame.time.Clock()

# ---------------------------
# GAME STATE
# ---------------------------
screen_scroll = 0
bg_scroll = 0
level = 1
start_game = False
show_tutorial = True
paused = False
damage_flash_alpha = 0
player_dead_screen_active = False
death_screen_offset = -SCREEN_HEIGHT
game_completed_screen_active = False  # <-- New state for win screen
# --- New variables for "open from middle" animation ---
game_completed_scale_w = 0  # Start at 0 width
game_completed_scale_h = 0  # Start at 0 height
DEATH_SCREEN_SPEED = 10
# --- Speed for the new animation (aspect ratio 800:640 is 1.25:1) ---
COMPLETED_ANIM_SPEED_H = 10  # How fast it opens vertically
COMPLETED_ANIM_SPEED_W = int(COMPLETED_ANIM_SPEED_H * (SCREEN_WIDTH / SCREEN_HEIGHT))  # Keeps aspect ratio
tutorial_alpha = 0

# player control flags
moving_left = False
moving_right = False
shoot_pressed = False
grenade_pressed = False
grenade_thrown = False

# key bindings (easily editable)
key_bindings = {
    "left": pygame.K_a,
    "right": pygame.K_d,
    "jump": pygame.K_w,
    "shoot": pygame.BUTTON_LEFT,  # Right mouse button
    "grenade": pygame.BUTTON_RIGHT,  # Left mouse button
    "pause": pygame.K_p,
    "escape": pygame.K_ESCAPE
}


# helper: safe image loader
def load_img(path, convert_alpha=True):
    if not os.path.exists(path):
        # fallback: create a placeholder surface
        print(f"ERROR: Image not found at {path}. Creating placeholder.")
        surf = pygame.Surface((TILE_SIZE, TILE_SIZE))
        surf.fill((255, 0, 255))
        return surf.convert_alpha() if convert_alpha else surf.convert()
    return pygame.image.load(path).convert_alpha() if convert_alpha else pygame.image.load(path).convert()


# ---------------------------
# LOAD ASSETS (images, sounds)
# ---------------------------
# ... (other image loading) ...

# ORIGINAL button images (for in-game use like pause menu)
# load button images
start_btn_img = pygame.image.load('img/start_btn.png').convert_alpha()
exit_btn_img = pygame.image.load('img/exit_btn.png').convert_alpha()
resume_btn_img = pygame.image.load('img/resume_btn.png').convert_alpha()
restart_img = pygame.image.load('img/restart_btn.png').convert_alpha()
exit_btn1_img = pygame.image.load('img/exit_btn1.png').convert_alpha()

# --- NEW: Load Game Completed Screen Buttons ---
# Using the exact file names you provided
game_complete_main_menu_img = pygame.image.load('img/game_complete_main_menu_btn.png').convert_alpha()
game_complete_exit_img = pygame.image.load('img/game_complete_exit_btn.png').convert_alpha()

# --- Pause Menu Restart Button (unique image) ---
restart_pause_img = pygame.image.load('img/pause_restart_btn.png').convert_alpha()
restart_pause_img = pygame.transform.scale(restart_pause_img, (MENU_BUTTON_WIDTH, MENU_BUTTON_HEIGHT))
# --- Pause Menu Exit Button (unique image) ---
exit_pause_img = pygame.image.load('img/pause_exit_btn.png').convert_alpha()
exit_pause_img = pygame.transform.scale(exit_pause_img, (MENU_BUTTON_WIDTH, MENU_BUTTON_HEIGHT))

# Scale the original images if they are used elsewhere
start_btn_img = pygame.transform.scale(start_btn_img, (MENU_BUTTON_WIDTH, MENU_BUTTON_HEIGHT))
exit_btn_img = pygame.transform.scale(exit_btn_img, (MENU_BUTTON_WIDTH, MENU_BUTTON_HEIGHT))
resume_btn_img = pygame.transform.scale(resume_btn_img, (MENU_BUTTON_WIDTH, MENU_BUTTON_HEIGHT))
restart_img = pygame.transform.scale(restart_img, (IN_GAME_BUTTON_WIDTH, IN_GAME_BUTTON_HEIGHT))
exit_btn1_img = pygame.transform.scale(exit_btn1_img, (IN_GAME_BUTTON_WIDTH, IN_GAME_BUTTON_HEIGHT))

# --- NEW: Scale Game Completed Screen Buttons ---
# We'll use the same size as the other in-game buttons
game_complete_main_menu_img = pygame.transform.scale(game_complete_main_menu_img,
                                                     (IN_GAME_BUTTON_WIDTH, IN_GAME_BUTTON_HEIGHT))
game_complete_exit_img = pygame.transform.scale(game_complete_exit_img, (IN_GAME_BUTTON_WIDTH, IN_GAME_BUTTON_HEIGHT))

# --- Main Menu Button images (TRANSPARENT) ---
start_img_main_menu_transparent = pygame.Surface((MENU_BUTTON_WIDTH, MENU_BUTTON_HEIGHT), pygame.SRCALPHA)
start_img_main_menu_transparent.fill((0, 0, 0, 0))  # Fully transparent

exit_img_main_menu_transparent = pygame.Surface((MENU_BUTTON_WIDTH, MENU_BUTTON_HEIGHT), pygame.SRCALPHA)
exit_img_main_menu_transparent.fill((0, 0, 0, 0))  # Fully transparent
exit_button_death_screen = button.Button(0, 0, exit_btn1_img, 1)

# ---------------------------
# Create Buttons + Sprite Groups
# ---------------------------
start_button = button.Button(0, 0, start_img_main_menu_transparent, 1.1)
exit_button = button.Button(0, 0, exit_img_main_menu_transparent, 1.1)
restart_button_in_game = button.Button(0, 0, restart_img, 1)
resume_button = button.Button(0, 0, resume_btn_img, 1)
exit_button_pause = button.Button(0, 0, exit_pause_img, 1)
restart_button_pause = button.Button(0, 0, restart_pause_img, 1)

# --- NEW: Create Game Completed Button Objects ---
game_complete_main_menu_button = button.Button(0, 0, game_complete_main_menu_img, 1)
game_complete_exit_button = button.Button(0, 0, game_complete_exit_img, 1)

# buttons
start_img_main_menu = pygame.Surface((MENU_BUTTON_WIDTH, MENU_BUTTON_HEIGHT), pygame.SRCALPHA)
start_img_main_menu.fill((0, 0, 0, 0))  # Fill with transparent black

exit_img_main_menu = pygame.Surface((MENU_BUTTON_WIDTH, MENU_BUTTON_HEIGHT), pygame.SRCALPHA)
exit_img_main_menu.fill((0, 0, 0, 0))  # Fill with transparent black

# background
pine1_img = load_img('img/Background/pine1.png')
pine2_img = load_img('img/Background/pine2.png')
mountain_img = load_img('img/Background/mountain.png')
sky_img = load_img('img/Background/sky_cloud.png')
main_menu_bg_img = load_img('img/front_page.png')
main_menu_bg_img = pygame.transform.scale(main_menu_bg_img, (SCREEN_WIDTH, SCREEN_HEIGHT))
game_over_bg_img = load_img('img/game_over_bg_img.png')
game_over_bg_img = pygame.transform.scale(game_over_bg_img, (SCREEN_WIDTH, SCREEN_HEIGHT))

# --- ### NEW ### Load the image for the 'Game Completed' screen ---
# --- Make sure you have an image saved at this path! ---
game_completed_bg_img = load_img('img/game_completed_bg.png')
game_completed_bg_img = pygame.transform.scale(game_completed_bg_img, (SCREEN_WIDTH, SCREEN_HEIGHT))
# --- End of new background loading ---


# tile images list
img_list = []
for x in range(TILE_TYPES):
    tile_path = f'img/Tile/{x}.png'
    img = load_img(tile_path, convert_alpha=True)
    img = pygame.transform.scale(img, (TILE_SIZE, TILE_SIZE))
    img_list.append(img)

# icons
bullet_img = load_img('img/icons/bullet1.png')
bullet_img = pygame.transform.scale(bullet_img, (20, 20))
enemy_bullet_img = load_img('img/icons/bullet.png')
enemy_bullet_img = pygame.transform.scale(enemy_bullet_img, (20, 10))
grenade_img = load_img('img/icons/grenade.png')
health_box_img = load_img('img/icons/health_box.png')
ammo_box_img = load_img('img/icons/ammo_box.png')
grenade_box_img = load_img('img/icons/grenade_box.png')
item_boxes = {'Health': health_box_img, 'Ammo': ammo_box_img, 'Grenade': grenade_box_img}

# explosion frames
explosion_frames = []
for num in range(1, 6):
    path = f'img/explosion/exp{num}.png'
    explosion_frames.append(load_img(path))


# sounds (best-effort, optional)
def load_sound(path):
    try:
        return pygame.mixer.Sound(path)
    except Exception:
        return None


SFX_SHOOT = load_sound('sfx/shoot.wav')
SFX_HIT = load_sound('sfx/hit.wav')
SFX_EXPLOSION = load_sound('sfx/explosion.wav')
MUSIC = 'sfx/music.ogg'
if os.path.exists(MUSIC):
    try:
        pygame.mixer.music.load(MUSIC)
        pygame.mixer.music.set_volume(0.4)
        pygame.mixer.music.play(-1)
    except Exception:
        pass

# ---------------------------
# COLORS & FONT
# ---------------------------
BG = (144, 201, 120)
RED = (255, 0, 0)
WHITE = (255, 255, 255)
GREEN = (0, 255, 0)
BLACK = (0, 0, 0)
HUD_BG = (20, 20, 20, 160)

# font
font = pygame.font.Font('font/VT323-Regular.ttf', 25)
big_font = pygame.font.Font('font/VT323-Regular.ttf', 45)


def draw_text(text, font_obj, color, x, y):
    img = font_obj.render(text, True, color)
    screen.blit(img, (x, y))


# ---------------------------
# UTILS: Save / Load
# ---------------------------
def save_game(level_to_save, player_obj):
    try:
        data = {
            "level": level_to_save,
            "player": {
                "health": player_obj.health,
                "ammo": player_obj.ammo,
                "grenades": player_obj.grenades,
                "x": player_obj.rect.x,
                "y": player_obj.rect.y
            }
        }
        with open(SAVE_FILE, "w") as f:
            json.dump(data, f)
        return True
    except Exception as e:
        print("Save failed:", e)
        return False


def load_game():
    if not Path(SAVE_FILE).exists():
        return None
    try:
        with open(SAVE_FILE, "r") as f:
            return json.load(f)
    except Exception:
        return None


# ---------------------------
# CORE CLASSES (Soldier, World, Items, etc.)
# ---------------------------
class Soldier(pygame.sprite.Sprite):
    def __init__(self, char_type, x, y, scale, speed, ammo, grenades):
        pygame.sprite.Sprite.__init__(self)
        self.alive = True
        self.char_type = char_type
        self.speed = speed
        self.ammo = ammo
        self.start_ammo = ammo
        self.shoot_cooldown = 0
        self.grenades = grenades
        self.health = 100
        self.max_health = self.health
        self.direction = 1
        self.vel_y = 0
        self.jump = False
        self.in_air = True
        self.flip = False
        self.animation_list = []
        self.frame_index = 0
        self.action = 0
        self.update_time = pygame.time.get_ticks()
        # ai variables
        self.move_counter = 0
        self.vision = pygame.Rect(0, 0, 150, 20)
        self.idling = False
        self.idling_counter = 0

        # load animations (folders like img/player/Idle/*)
        animation_types = ['Idle', 'Run', 'Jump', 'Death']
        for animation in animation_types:
            temp_list = []
            folder = f'img/{self.char_type}/{animation}'
            if os.path.isdir(folder):
                frames = sorted(os.listdir(folder), key=lambda f: int(Path(f).stem) if f.split('.')[0].isdigit() else f)
                for i in range(len(frames)):
                    img = load_img(f'{folder}/{i}.png')
                    img = pygame.transform.scale(img, (int(img.get_width() * scale), int(img.get_height() * scale)))
                    temp_list.append(img)
            if not temp_list:
                # fallback: single colored surface
                surf = pygame.Surface((TILE_SIZE, TILE_SIZE))
                surf.fill((200, 200, 200))
                temp_list.append(surf)
            self.animation_list.append(temp_list)

        self.image = self.animation_list[self.action][self.frame_index]
        self.rect = self.image.get_rect()
        self.rect.center = (x, y)
        self.width = self.image.get_width()
        self.height = self.image.get_height()

    def update(self):
        self.update_animation()
        self.check_alive()
        if self.shoot_cooldown > 0:
            self.shoot_cooldown -= 1

    def move(self, moving_left, moving_right):
        global screen_scroll, bg_scroll
        screen_scroll_local = 0  # local delta to return
        dx = 0
        dy = 0

        # horizontal movement
        if moving_left:
            dx = -self.speed
            self.flip = True
            self.direction = -1
        if moving_right:
            dx = self.speed
            self.flip = False
            self.direction = 1

        # jump
        if self.jump and not self.in_air:
            self.vel_y = -15
            self.jump = False
            self.in_air = True

        # gravity
        self.vel_y += GRAVITY
        if self.vel_y > 10:
            self.vel_y = 10  # clamp
        dy += self.vel_y

        # collision with tiles
        for tile in world.obstacle_list:
            # x direction
            if tile[1].colliderect(self.rect.x + dx, self.rect.y, self.width, self.height):
                dx = 0
                if self.char_type == 'enemy':
                    self.direction *= -1
                    self.move_counter = 0
            # y direction
            if tile[1].colliderect(self.rect.x, self.rect.y + dy, self.width, self.height):
                # jumping and hits underside
                if self.vel_y < 0:
                    self.vel_y = 0
                    dy = tile[1].bottom - self.rect.top
                # falling
                elif self.vel_y >= 0:
                    self.vel_y = 0
                    self.in_air = False
                    dy = tile[1].top - self.rect.bottom

        # water collision
        if pygame.sprite.spritecollide(self, water_group, False):
            self.health = 0

        # exit collision -> level complete
        level_complete = False
        if pygame.sprite.spritecollide(self, exit_group, False):
            level_complete = True

        # fallen off map
        if self.rect.bottom > SCREEN_HEIGHT:
            self.health = 0

        # block leaving screen for player
        if self.char_type == 'player':
            if self.rect.left + dx < 0 or self.rect.right + dx > SCREEN_WIDTH:
                dx = 0

        # apply changes
        self.rect.x += dx
        self.rect.y += dy

        # scrolling behavior for player
        if self.char_type == 'player':
            # if player near right or left edge, scroll world
            if ((self.rect.right > SCREEN_WIDTH - SCROLL_THRESH and bg_scroll < (
                    world.level_length * TILE_SIZE) - SCREEN_WIDTH)
                    or (self.rect.left < SCROLL_THRESH and bg_scroll > abs(dx))):
                self.rect.x -= dx
                screen_scroll_local = -dx

        return screen_scroll_local, level_complete

    def shoot(self):
        if self.shoot_cooldown == 0 and self.ammo > 0:
            self.ammo -= 1
            self.shoot_cooldown = 20

            # Create bullet based on shooter type
            bullet = Bullet(
                self.rect.centerx + (0.75 * self.rect.size[0] * self.direction),
                self.rect.centery,
                self.direction,
                self.char_type  # 'player' or 'enemy'
            )
            bullet_group.add(bullet)

            # Play shoot sound
            shot_fx.play()

    def ai(self):
        if self.alive and player.alive:
            if not self.idling and random.randint(1, 200) == 1:
                self.update_action(0)  # 0: idle
                self.idling = True
                self.idling_counter = 50

            # Check if the AI sees the player
            if self.vision.colliderect(player.rect):
                # Stop running and turn to face the player
                self.update_action(0)  # 0: idle

                # --- ADD THIS LOGIC ---
                # Check which side of the enemy the player is on
                if player.rect.centerx > self.rect.centerx:
                    # Player is to the right, so face right
                    self.direction = 1
                    self.flip = False
                else:
                    # Player is to the left, so face left
                    self.direction = -1
                    self.flip = True
                # --- END OF ADDED LOGIC ---

                self.shoot()  # Now the enemy shoots in the correct direction
            else:
                # If player is not seen, continue patrolling
                if not self.idling:
                    if self.direction == 1:
                        ai_moving_right = True
                    else:
                        ai_moving_right = False
                    ai_moving_left = not ai_moving_right
                    self.move(ai_moving_left, ai_moving_right)
                    self.update_action(1)  # 1: run
                    self.move_counter += 1
                    # Update AI vision as the enemy moves
                    self.vision.center = (self.rect.centerx + 75 * self.direction, self.rect.centery)

                    if self.move_counter > TILE_SIZE:
                        self.direction *= -1
                        self.move_counter *= -1
                else:
                    self.idling_counter -= 1
                    if self.idling_counter <= 0:
                        self.idling = False

        # scroll with world
        self.rect.x += screen_scroll

    def update_animation(self):
        ANIMATION_COOLDOWN = 100
        # prevent out-of-range errors
        if self.action >= len(self.animation_list):
            self.action = 0
        if self.frame_index >= len(self.animation_list[self.action]):
            self.frame_index = 0
        self.image = self.animation_list[self.action][self.frame_index]
        if pygame.time.get_ticks() - self.update_time > ANIMATION_COOLDOWN:
            self.update_time = pygame.time.get_ticks()
            self.frame_index += 1
            if self.frame_index >= len(self.animation_list[self.action]):
                if self.action == 3:
                    # Keep enemy on last frame
                    self.frame_index = len(self.animation_list[self.action]) - 1
                    # Remove the sprite from all groups
                    self.kill()
                else:
                    self.frame_index = 0

    def update_action(self, new_action):
        if new_action != self.action:
            self.action = new_action
            self.frame_index = 0
            self.update_time = pygame.time.get_ticks()

    def check_alive(self):
        if self.health <= 0:
            if self.alive:
                # play hit sound when dying
                if SFX_HIT:
                    SFX_HIT.play()
            self.health = 0
            self.speed = 0
            self.alive = False
            self.update_action(3)

    def draw(self):
        screen.blit(pygame.transform.flip(self.image, self.flip, False), self.rect)


class World():
    def __init__(self):
        self.obstacle_list = []
        self.level_length = 0

    def process_data(self, data):
        self.level_length = len(data[0])
        player_local = None
        health_bar_local = None

        for y, row in enumerate(data):
            for x, tile in enumerate(row):
                if tile >= 0:
                    img = img_list[tile]
                    img_rect = img.get_rect()
                    img_rect.x = x * TILE_SIZE
                    img_rect.y = y * TILE_SIZE
                    tile_data = (img, img_rect)
                    if 0 <= tile <= 8:
                        self.obstacle_list.append(tile_data)
                    elif 9 <= tile <= 10:
                        water = Water(img, x * TILE_SIZE, y * TILE_SIZE)
                        water_group.add(water)
                    elif 11 <= tile <= 14:
                        decoration = Decoration(img, x * TILE_SIZE, y * TILE_SIZE)
                        decoration_group.add(decoration)
                    elif tile == 15:
                        # --- Player ammo set to 50 ---
                        player_local = Soldier('player', x * TILE_SIZE, y * TILE_SIZE, 1.65, 5, 50, 5)
                        health_bar_local = HealthBar(10, 10, player_local.health, player_local.max_health)
                    elif tile == 16:
                        enemy = Soldier('enemy', x * TILE_SIZE, y * TILE_SIZE, 1.65, 2, 20, 0)
                        enemy_group.add(enemy)
                    elif tile == 17:
                        item_box = ItemBox('Ammo', x * TILE_SIZE, y * TILE_SIZE)
                        item_box_group.add(item_box)
                    elif tile == 18:
                        item_box = ItemBox('Grenade', x * TILE_SIZE, y * TILE_SIZE)
                        item_box_group.add(item_box)
                    elif tile == 19:
                        item_box = ItemBox('Health', x * TILE_SIZE, y * TILE_SIZE)
                        item_box_group.add(item_box)
                    elif tile == 20:
                        exit_sprite = Exit(img, x * TILE_SIZE, y * TILE_SIZE)
                        exit_group.add(exit_sprite)

        return player_local, health_bar_local

    def draw(self):
        for tile in self.obstacle_list:
            tile[1][0] += screen_scroll
            screen.blit(tile[0], tile[1])


class Decoration(pygame.sprite.Sprite):
    def __init__(self, img, x, y):
        pygame.sprite.Sprite.__init__(self)
        self.image = img
        self.rect = self.image.get_rect()
        self.rect.midtop = (x + TILE_SIZE // 2, y + (TILE_SIZE - self.image.get_height()))

    def update(self):
        self.rect.x += screen_scroll


class Water(pygame.sprite.Sprite):
    def __init__(self, img, x, y):
        pygame.sprite.Sprite.__init__(self)
        self.image = img
        self.rect = self.image.get_rect()
        self.rect.midtop = (x + TILE_SIZE // 2, y + (TILE_SIZE - self.image.get_height()))

    def update(self):
        self.rect.x += screen_scroll


class Exit(pygame.sprite.Sprite):
    def __init__(self, img, x, y):
        pygame.sprite.Sprite.__init__(self)
        self.image = img
        self.rect = self.image.get_rect()
        self.rect.midtop = (x + TILE_SIZE // 2, y + (TILE_SIZE - self.image.get_height()))

    def update(self):
        self.rect.x += screen_scroll


class ItemBox(pygame.sprite.Sprite):
    def __init__(self, item_type, x, y):
        pygame.sprite.Sprite.__init__(self)
        self.item_type = item_type
        self.image = item_boxes[self.item_type]
        self.rect = self.image.get_rect()
        self.rect.midtop = (x + TILE_SIZE // 2, y + (TILE_SIZE - self.image.get_height()))

    def update(self):
        self.rect.x += screen_scroll
        if pygame.sprite.collide_rect(self, player):
            if self.item_type == 'Health':
                player.health += 50
                if player.health > player.max_health:
                    player.health = player.max_health
            elif self.item_type == 'Ammo':
                player.ammo += 15
            elif self.item_type == 'Grenade':
                player.grenades += 3
            self.kill()


class HealthBar():
    def __init__(self, x, y, health, max_health):
        self.x = x
        self.y = y
        self.health = health
        self.max_health = max_health
        self.width = 150
        self.height = 20
        # Set a corner radius for the rounded rectangles
        self.border_radius = 4

    def draw(self, health):
        self.health = health
        # 肌 Clamp health ratio between 0 and 1 to prevent invalid color
        ratio = max(0, min(self.health / self.max_health if self.max_health > 0 else 0, 1))

        # --- Dynamic Color Calculation ---
        if ratio > 0.5:
            red_val = int(255 * (1 - ratio) * 2)
            green_val = 255
        else:
            red_val = 255
            green_val = int(255 * ratio * 2)

        health_color = (red_val, green_val, 0)

        # --- Drawing the enhanced bar ---
        # 1. Draw the dark grey outline with rounded corners
        outline_rect = pygame.Rect(self.x - 2, self.y - 2, self.width + 4, self.height + 4)
        pygame.draw.rect(screen, (40, 40, 40), outline_rect, border_radius=self.border_radius)

        # 2. Draw the red background (lost health) with rounded corners
        bg_rect = pygame.Rect(self.x, self.y, self.width, self.height)
        pygame.draw.rect(screen, RED, bg_rect, border_radius=self.border_radius)

        # 3. Draw the dynamic-colored health bar on top
        health_rect = pygame.Rect(self.x, self.y, self.width * ratio, self.height)
        pygame.draw.rect(screen, health_color, health_rect, border_radius=self.border_radius)

        # 4. Add a simple "glossy" shine effect near the top
        shine_height = self.height // 4
        shine_rect = pygame.Rect(self.x + 2, self.y + 2, (self.width * ratio) - 4, shine_height)
        pygame.draw.rect(screen, (255, 255, 255, 50), shine_rect, border_radius=self.border_radius // 2)


class Bullet(pygame.sprite.Sprite):
    def __init__(self, x, y, direction, shooter_type):
        pygame.sprite.Sprite.__init__(self)

        # Choose image based on who fired it
        if shooter_type == 'player':
            self.image = bullet_img
            self.speed = 12
            self.damage = 25
        else:  # enemy
            self.image = enemy_bullet_img
            self.speed = 8
            self.damage = 10

        self.rect = self.image.get_rect()
        self.rect.center = (x, y)
        self.direction = direction
        self.shooter_type = shooter_type  # Track who fired it (player/enemy)

    def update(self):
        # Move bullet
        self.rect.x += (self.direction * self.speed) + screen_scroll

        # Remove bullet if it leaves screen
        if self.rect.right < 0 or self.rect.left > SCREEN_WIDTH:
            self.kill()

        # Collision with walls
        for tile in world.obstacle_list:
            if tile[1].colliderect(self.rect):
                self.kill()

        # --- Collision logic ---
        # Check collision with player *only if* bullet was fired by enemy
        if self.shooter_type == 'enemy':
            if player and player.alive and self.rect.colliderect(player.rect):
                player.health -= self.damage
                self.kill()

        # Check collision with enemies *only if* bullet was fired by player
        elif self.shooter_type == 'player':
            for enemy in enemy_group:
                if enemy.alive and self.rect.colliderect(enemy.rect):
                    enemy.health -= self.damage
                    self.kill()
                    break  # Bullet is destroyed, stop checking other enemies


class Grenade(pygame.sprite.Sprite):
    def __init__(self, x, y, direction):
        pygame.sprite.Sprite.__init__(self)
        self.timer = 100
        self.vel_y = -11
        self.speed = 7
        self.image = grenade_img
        self.rect = self.image.get_rect()
        self.rect.center = (x, y)
        self.width = self.image.get_width()
        self.height = self.image.get_height()
        self.direction = direction

    def update(self):
        self.vel_y += GRAVITY
        dx = self.direction * self.speed
        dy = self.vel_y

        for tile in world.obstacle_list:
            if tile[1].colliderect(self.rect.x + dx, self.rect.y, self.width, self.height):
                self.direction *= -1
                dx = self.direction * self.speed
            if tile[1].colliderect(self.rect.x, self.rect.y + dy, self.width, self.height):
                self.speed = 0
                if self.vel_y < 0:
                    self.vel_y = 0
                    dy = tile[1].bottom - self.rect.top
                elif self.vel_y >= 0:
                    self.vel_y = 0
                    dy = tile[1].top - self.rect.bottom
        # update grenade position
        self.rect.x += dx + screen_scroll
        self.rect.y += dy
        # countdown timer
        self.timer -= 1
        if self.timer <= 0:
            self.kill()
            grenade_fx.play()
            explosion = Explosion(self.rect.x, self.rect.y, 0.5)
            explosion_group.add(explosion)
            if SFX_EXPLOSION:
                SFX_EXPLOSION.play()
            # Damage player
            if player and player.alive and abs(self.rect.centerx - player.rect.centerx) < TILE_SIZE * 2 and abs(
                    self.rect.centery - player.rect.centery) < TILE_SIZE * 2:
                player.health -= 50
                global damage_flash_alpha
                damage_flash_alpha = 200
            # Damage enemies
            for enemy in enemy_group:
                if enemy.alive and abs(self.rect.centerx - enemy.rect.centerx) < TILE_SIZE * 3 and abs(
                        self.rect.centery - enemy.rect.centery) < TILE_SIZE * 3:
                    # --- Grenade damage set to 100 ---
                    enemy.health -= 100


class Explosion(pygame.sprite.Sprite):
    def __init__(self, x, y, scale):
        pygame.sprite.Sprite.__init__(self)
        self.images = []
        for num in range(1, 6):
            img = load_img(f'img/explosion/exp{num}.png')
            img = pygame.transform.scale(img, (int(img.get_width() * scale), int(img.get_height() * scale)))
            self.images.append(img)
        self.frame_index = 0
        self.image = self.images[self.frame_index]
        self.rect = self.image.get_rect()
        self.rect.center = (x, y)
        self.counter = 0

    def update(self):
        self.rect.x += screen_scroll
        EXPLOSION_SPEED = 4
        self.counter += 1
        if self.counter >= EXPLOSION_SPEED:
            self.counter = 0
            self.frame_index += 1
            if self.frame_index >= len(self.images):
                self.kill()
            else:
                self.image = self.images[self.frame_index]


enemy_group = pygame.sprite.Group()
bullet_group = pygame.sprite.Group()
grenade_group = pygame.sprite.Group()
explosion_group = pygame.sprite.Group()
item_box_group = pygame.sprite.Group()
decoration_group = pygame.sprite.Group()
water_group = pygame.sprite.Group()
exit_group = pygame.sprite.Group()


# ---------------------------
# WORLD DATA LOAD & PLAYER CREATION
# ---------------------------


def reset_level_data():
    enemy_group.empty()
    bullet_group.empty()
    grenade_group.empty()
    explosion_group.empty()
    item_box_group.empty()
    decoration_group.empty()
    water_group.empty()
    exit_group.empty()

    data = []
    for row in range(ROWS):
        r = [-1] * COLS
        data.append(r)
    return data


# prepare world_data and instantiate world/player
world_data = reset_level_data()


# load level csv
def load_level_from_csv(level_no, data):
    path = f'level{level_no}_data.csv'
    if not os.path.exists(path):
        # If level file doesn't exist, return empty data
        # This can happen if MAX_LEVELS is 10 but only 3 level files exist
        # Or it can be used to handle the "dummy" world creation
        print(f"Warning: Could not find {path}. Loading empty level.")
        return data
    try:
        with open(path, newline='') as csvfile:
            reader = csv.reader(csvfile, delimiter=',')
            for x, row in enumerate(reader):
                if x >= ROWS:
                    break
                for y, tile in enumerate(row):
                    if y >= COLS:
                        break
                    try:
                        data[x][y] = int(tile)
                    except (ValueError, TypeError):
                        data[x][y] = -1
    except FileNotFoundError:
        print(f"Error: File {path} not found.")
        # Return the empty data array
        return data
    except Exception as e:
        print(f"Error loading level {level_no}: {e}")
        return data  # Return empty data on other errors
    return data


world_data = load_level_from_csv(level, world_data)
world = World()
player, health_bar = world.process_data(world_data)
# Ensure player and health_bar are never None after initial load
if player is None:
    player = Soldier('player', -100, -100, 1.65, 5, 50, 5)  # Create dummy player
    health_bar = HealthBar(10, 10, player.health, player.max_health)


# ---------------------------
# DRAW BACKGROUND / HUD / MENUS
# ---------------------------
def draw_bg():
    screen.fill(BG)
    width = sky_img.get_width()
    for x in range(5):
        screen.blit(sky_img, ((x * width) - bg_scroll * 0.5, 0))
        screen.blit(mountain_img, ((x * width) - bg_scroll * 0.6, SCREEN_HEIGHT - mountain_img.get_height() - 300))
        screen.blit(pine1_img, ((x * width) - bg_scroll * 0.7, SCREEN_HEIGHT - pine1_img.get_height() - 150))
        screen.blit(pine2_img, ((x * width) - bg_scroll * 0.8, SCREEN_HEIGHT - pine2_img.get_height()))


def draw_hud():
    # Only draw HUD if player exists
    if not player:
        return

    # semi-opaque rect
    rect = pygame.Surface((SCREEN_WIDTH, 70), pygame.SRCALPHA)
    rect.fill((10, 10, 10, 140))
    screen.blit(rect, (0, 0))
    # Health bar (numbers + bar)
    draw_text(f'Health: {player.health}/{player.max_health}', font, WHITE, 10, 8)
    if health_bar:
        health_bar.draw(player.health)
    # Ammo + grenades (icon + number)
    draw_text('Ammo:', font, WHITE, 10, 36)
    draw_text(str(player.ammo), font, WHITE, 80, 36)
    screen.blit(bullet_img, (120, 34))
    draw_text('Grenades:', font, WHITE, 160, 36)
    draw_text(str(player.grenades), font, WHITE, 270, 36)
    screen.blit(grenade_img, (310, 34))
    # level / progress indicator
    draw_text(f'Level: {level}/{MAX_LEVELS}', font, WHITE, SCREEN_WIDTH - 150, 8)
    # progress bar: based on bg_scroll and world level length
    if world and world.level_length > 0:
        max_scroll = (world.level_length * TILE_SIZE) - SCREEN_WIDTH
        if max_scroll > 0:
            progress = min(max(bg_scroll / max_scroll, 0), 1)
        else:
            progress = 1  # Consider level complete if no scrolling needed
        pygame.draw.rect(screen, WHITE, (SCREEN_WIDTH - 160, 36, 150, 10), 1)
        pygame.draw.rect(screen, GREEN, (SCREEN_WIDTH - 160, 36, int(150 * progress), 10))


def draw_menu():
    # Use the new background image (which is now scaled)
    screen.blit(main_menu_bg_img, (0, 0))

    # --- Calculate precise button positions ---
    # Horizontally center the buttons
    button_x = SCREEN_WIDTH // 2.6 - MENU_BUTTON_WIDTH // 2.6

    # Set specific vertical positions (you can tweak these by a few pixels if needed)
    start_button_y = 450
    exit_button_y = 538

    # Update the button rects before drawing
    start_button.rect.topleft = (button_x, start_button_y)
    exit_button.rect.topleft = (button_x, exit_button_y)
    # --- End of positioning logic ---

    if start_button.draw(screen):
        global show_tutorial, start_game
        show_tutorial = True
        start_game = True
    if exit_button.draw(screen):
        return False
    return True


def draw_tutorial_overlay():
    overlay = pygame.Surface((SCREEN_WIDTH - 150, SCREEN_HEIGHT - 200), pygame.SRCALPHA)
    overlay.fill((0, 0, 0, 150))
    x = 75
    y = 100
    screen.blit(overlay, (x, y))
    border_rect = pygame.Rect(x, y, overlay.get_width(), overlay.get_height())
    pygame.draw.rect(screen, WHITE, border_rect, 2)
    draw_text("<< CONTROLS >>", big_font, WHITE, x + 210, y + 20)
    draw_text("Move: A / D Keys", font, WHITE, x + 40, y + 100)
    draw_text("Jump: W Key", font, WHITE, x + 40, y + 140)
    draw_text("Shoot: Left Click", font, WHITE, x + 40, y + 180)
    draw_text("Throw Grenade: Right Click", font, WHITE, x + 350, y + 100)
    draw_text("Pause Game: P Key", font, WHITE, x + 350, y + 140)
    draw_text("Tip: Use grenades to clear groups of enemies.", font, WHITE, x + 120, y + 220)
    draw_text("Press P to continue...", font, WHITE, x + 220, y + 350)


def handle_player_death():
    """
    Handles the death screen animation and restart/exit buttons.
    Freezes gameplay, shows death overlay, allows restart/quit.
    """
    pygame.mixer.music.stop()
    global player_dead_screen_active, death_screen_offset
    global bg_scroll, world_data, world, player, health_bar, screen_scroll

    # Initialize death screen if not already active
    if not player_dead_screen_active:
        player_dead_screen_active = True
        death_screen_offset = -SCREEN_HEIGHT  # slide in from top

    # Stop scrolling
    screen_scroll = 0

    # Animate slide down
    if death_screen_offset < 0:
        death_screen_offset += DEATH_SCREEN_SPEED
        if death_screen_offset > 0:
            death_screen_offset = 0

    # --- DRAW DEATH SCREEN ---
    screen.blit(game_over_bg_img, (0, death_screen_offset))

    # Button positions
    restart_button_x = 90
    exit_button_x = 410
    buttons_y = 500

    restart_button_in_game.rect.topleft = (restart_button_x, buttons_y + death_screen_offset)
    exit_button_death_screen.rect.topleft = (exit_button_x, buttons_y + death_screen_offset)

    # Enable buttons only once screen has slid fully down
    if death_screen_offset == 0:
        if restart_button_in_game.draw(screen):
            # Restart logic
            player_dead_screen_active = False
            death_screen_offset = -SCREEN_HEIGHT
            bg_scroll = 0
            world_data = reset_level_data()
            world_data = load_level_from_csv(level, world_data)  # Reload current level
            world = World()
            player, health_bar = world.process_data(world_data)
            pygame.mixer.music.play(-1, 0.0, 500)

        if exit_button_death_screen.draw(screen):
            pygame.quit()
            sys.exit()

    # --- UPDATE DISPLAY ---
    pygame.display.update()


def handle_game_completed():
    """
    Handles the game completed screen animation and restart/exit buttons.
    Animates by scaling up from the center.
    """
    # --- Updated global variables ---
    global game_completed_screen_active, game_completed_scale_w, game_completed_scale_h
    global bg_scroll, world_data, world, player, health_bar, screen_scroll, level
    global start_game  # <-- ### NEW: Need to access start_game ###

    # Stop scrolling
    screen_scroll = 0

    # --- Animate "open from middle" ---
    animation_complete = False
    if game_completed_scale_h < SCREEN_HEIGHT:
        # Increase the scale dimensions
        game_completed_scale_h += COMPLETED_ANIM_SPEED_H
        game_completed_scale_w += COMPLETED_ANIM_SPEED_W

        # Clamp to max size
        if game_completed_scale_h >= SCREEN_HEIGHT:
            game_completed_scale_h = SCREEN_HEIGHT
            game_completed_scale_w = SCREEN_WIDTH
            animation_complete = True
    else:
        animation_complete = True

    # --- Draw the scaled image, centered ---
    # We scale the original full-size image down (or up) to the current animation size
    scaled_bg = pygame.transform.scale(game_completed_bg_img,
                                       (int(game_completed_scale_w), int(game_completed_scale_h)))
    scaled_rect = scaled_bg.get_rect(center=(SCREEN_WIDTH // 2, SCREEN_HEIGHT // 2))

    # We must clear the screen (or draw_bg) first to avoid trails
    draw_bg()
    screen.blit(scaled_bg, scaled_rect)

    # --- Only draw buttons and text AFTER animation is complete ---
    if animation_complete:

        # Button positions (same as death screen)
        restart_button_x = 30
        exit_button_x = 500
        buttons_y = 500

        # --- ### NEW: Use the new button objects and positions ### ---
        game_complete_main_menu_button.rect.topleft = (restart_button_x, buttons_y)  # Positioned on the left
        game_complete_exit_button.rect.topleft = (exit_button_x, buttons_y)  # Positioned on the right

        # Draw new buttons and handle logic
        if game_complete_main_menu_button.draw(screen):
            # --- ### NEW: Go to Main Menu Logic ### ---
            start_game = False  # This sends the game loop back to the menu

            # Reset game state for a fresh start
            game_completed_screen_active = False
            game_completed_scale_w = 0
            game_completed_scale_h = 0
            level = 1
            bg_scroll = 0
            world_data = reset_level_data()
            world_data = load_level_from_csv(level, world_data)
            world = World()
            player, health_bar = world.process_data(world_data)
            pygame.mixer.music.play(-1, 0.0, 500)  # Restart music

        # --- ### BUG FIX: Changed 'if' to 'elif' to prevent click-through ### ---
        elif game_complete_exit_button.draw(screen):
            pygame.quit()
            sys.exit()

    # --- UPDATE DISPLAY ---
    pygame.display.update()


# ---------------------------
# GAME LOOP
# ---------------------------
run = True
while run:
    clock.tick(FPS)

    # -----------------------
    # menu / gameplay states
    # -----------------------
    if not start_game:
        if not draw_menu():
            run = False
        pygame.display.update()  # Update menu screen

    else:
        # --- NEW LOGIC ORDER ---
        # 1. Check for game completed screen
        if game_completed_screen_active:
            handle_game_completed()  # This function handles its own display update

        # 2. Check for player death screen
        elif player and not player.alive:
            handle_player_death()  # This function handles its own display update

        # 3. Check for pause menu
        elif paused:
            # Draw background and dim overlay
            draw_bg()
            world.draw()
            draw_hud()
            overlay = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT), pygame.SRCALPHA)
            overlay.fill((0, 0, 0, 180))
            screen.blit(overlay, (0, 0))
            draw_text("PAUSED", big_font, WHITE, SCREEN_WIDTH // 2 - 80, SCREEN_HEIGHT // 2 - 200)

            # --- Layout for Resume, Restart, Exit ---
            button_x = SCREEN_WIDTH // 2 - MENU_BUTTON_WIDTH // 2
            resume_button_y = SCREEN_HEIGHT // 2 - 120
            restart_button_y = SCREEN_HEIGHT // 2 - 20
            exit_button_y = SCREEN_HEIGHT // 2 + 80

            # Position buttons
            resume_button.rect.topleft = (button_x, resume_button_y)
            restart_button_pause.rect.topleft = (button_x, restart_button_y)
            exit_button_pause.rect.topleft = (button_x, exit_button_y)

            # Draw and handle buttons
            if resume_button.draw(screen):
                paused = False  # Resume game
            if restart_button_pause.draw(screen):
                # Restart the level
                bg_scroll = 0
                world_data = reset_level_data()
                world_data = load_level_from_csv(level, world_data)
                world = World()
                player, health_bar = world.process_data(world_data)
                paused = False  # Unpause after restart
            if exit_button_pause.draw(screen):
                run = False

            pygame.display.update()  # Update pause screen

        # 4. Main gameplay logic (player alive, game not complete, not paused)
        else:
            # Main gameplay drawing
            draw_bg()
            world.draw()
            draw_hud()

            # draw tutorial overlay if needed
            if show_tutorial:
                draw_tutorial_overlay()

            # update and draw player
            if player:
                player.update()
                player.draw()

            # enemies
            for enemy in enemy_group:
                enemy.ai()
                enemy.update()
                enemy.draw()

            # groups update & draw
            bullet_group.update()
            grenade_group.update()
            explosion_group.update()
            item_box_group.update()
            decoration_group.update()
            water_group.update()
            exit_group.update()

            bullet_group.draw(screen)
            grenade_group.draw(screen)
            explosion_group.draw(screen)
            item_box_group.draw(screen)
            decoration_group.draw(screen)
            water_group.draw(screen)
            exit_group.draw(screen)

            # player actions (we know player is alive here)
            if shoot_pressed and not show_tutorial:
                player.shoot()
            if grenade_pressed and not grenade_thrown and player.grenades > 0 and not show_tutorial:
                g = Grenade(player.rect.centerx + (0.5 * player.rect.size[0] * player.direction), player.rect.top,
                            player.direction)
                grenade_group.add(g)
                player.grenades -= 1
                grenade_thrown = True

            # set animation state
            if player.in_air:
                player.update_action(2)
            elif moving_left or moving_right:
                player.update_action(1)
            else:
                player.update_action(0)

            # move player & update scrolls
            screen_scroll, level_complete = player.move(moving_left, moving_right)
            bg_scroll -= screen_scroll

            # --- ### THIS IS THE CORRECTED LOGIC ### ---
            if level_complete:
                level += 1  # Increment level *before* checking
                bg_scroll = 0

                if level > MAX_LEVELS:
                    # Player has finished the last level
                    game_completed_screen_active = True
                    game_completed_scale_w = 0  # <-- Reset new variable
                    game_completed_scale_h = 0  # <-- Reset new variable
                    pygame.mixer.music.stop()

                    # Create a dummy world and player to prevent crashes
                    # before the win screen takes over.
                    # Make the player *alive* but off-screen.
                    world_data = reset_level_data()
                    world = World()
                    player = Soldier('player', -100, -100, 1.65, 5, 0, 0)  # Dummy player
                    # We DO NOT set player.alive = False.
                    # The game_completed_screen_active flag will take priority.
                    health_bar = HealthBar(10, 10, 0, 100)

                else:
                    # Not the max level, so just go to the next level
                    world_data = reset_level_data()
                    world_data = load_level_from_csv(level, world_data)
                    world = World()
                    player, health_bar = world.process_data(world_data)
                    # Handle case where new level fails to load a player
                    if player is None:
                        player = Soldier('player', 100, 300, 1.65, 5, 50, 5)  # Failsafe player
                        health_bar = HealthBar(10, 10, player.health, player.max_health)

            # --- Draw damage flash here ---
            if damage_flash_alpha > 0:
                flash = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT), pygame.SRCALPHA)
                flash.fill((255, 0, 0, int(damage_flash_alpha)))
                screen.blit(flash, (0, 0))
                damage_flash_alpha = max(0, damage_flash_alpha - 10)

            pygame.display.update()  # Update main gameplay screen

    # Note: Damage flash is now drawn *inside* the main gameplay block
    # before the update, so it appears correctly on top of gameplay.

    # -----------------------
    # EVENTS
    # -----------------------
    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            run = False

        # --- MOUSE BUTTON HANDLING ---
        if event.type == pygame.MOUSEBUTTONDOWN:
            if event.button == 3:  # Right Mouse Button = grenade
                grenade_pressed = True
            if event.button == 1:  # Left Mouse Button = shoot
                shoot_pressed = True

        if event.type == pygame.MOUSEBUTTONUP:
            if event.button == 3:
                grenade_pressed = False
                grenade_thrown = False
            if event.button == 1:
                shoot_pressed = False
        # --- END MOUSE HANDLING ---

        # --- KEY DOWN EVENTS ---
        if event.type == pygame.KEYDOWN:

            # 白 Block all gameplay keys if tutorial is showing
            if show_tutorial:
                # Only P works to continue from tutorial
                if event.key == key_bindings["pause"]:
                    show_tutorial = False
                    paused = False  # ensure game starts unpaused
                continue  # skip other keys while tutorial visible

            # Check for pause/escape keys *even if* player is dead or game is won
            # (Though 'p' is blocked below, 'escape' should always work)
            if event.key == key_bindings["escape"]:
                run = False

            # 隼 Pause toggle (only works during gameplay)
            if event.key == key_bindings["pause"] and start_game:
                # Don't allow pausing on death/win screens
                if player and player.alive and not game_completed_screen_active:
                    paused = not paused

            # Only process gameplay keys if alive, not paused, and game not won
            if player and player.alive and not paused and not game_completed_screen_active:
                if event.key == key_bindings["left"]:
                    moving_left = True
                if event.key == key_bindings["right"]:
                    moving_right = True
                if event.key == key_bindings["jump"]:
                    player.jump = True
                    jump_fx.play()

                # Shooting and grenade keys (now handled by mouse)
                # if event.key == key_bindings["shoot"]:
                #     shoot_pressed = True
                # if event.key == key_bindings["grenade"]:
                #     grenade_pressed = True

        # --- KEY UP EVENTS ---
        if event.type == pygame.KEYUP:
            if event.key == key_bindings["left"]:
                moving_left = False
            if event.key == key_bindings["right"]:
                moving_right = False

            # (Shooting and grenade keys now handled by mouse)
            # if event.key == key_bindings["shoot"]:
            shoot_pressed = False
            # if event.key == key_bindings["grenade"]:
            #     grenade_pressed = False
            #     grenade_thrown = False

    # Moved all pygame.display.update() calls into their respective
    # game state blocks (menu, win, dead, pause, gameplay)
    # This avoids multiple updates per frame.

pygame.quit()
sys.exit()  # Use sys.exit() for a cleaner exit