import pygame
import random
import sys
from enum import Enum

# Initialize Pygame
pygame.init()

# Constants
SCREEN_WIDTH = 800
SCREEN_HEIGHT = 600
CELL_SIZE = 40
FPS = 60

# Colors
BLACK = (0, 0, 0)
WHITE = (255, 255, 255)
BLUE = (0, 100, 255)
RED = (255, 0, 0)
GREEN = (0, 255, 0)
YELLOW = (255, 255, 0)
PURPLE = (160, 32, 240)
ORANGE = (255, 165, 0)
GRAY = (128, 128, 128)

class GameState(Enum):
    MENU = 1
    PLAYING = 2
    PAUSED = 3
    LEVEL_COMPLETE = 4
    GAME_OVER = 5
    VICTORY = 6

class PowerUpType(Enum):
    SPEED = 1
    INVINCIBILITY = 2
    SCORE_MULTIPLIER = 3
    EXTRA_LIFE = 4

class PowerUp:
    def __init__(self, x, y, type):
        self.x = x
        self.y = y
        self.type = type
        self.active = True
        self.duration = 300  # frames
        
    def draw(self, screen):
        if self.active:
            color = {
                PowerUpType.SPEED: YELLOW,
                PowerUpType.INVINCIBILITY: PURPLE,
                PowerUpType.SCORE_MULTIPLIER: ORANGE,
                PowerUpType.EXTRA_LIFE: GREEN
            }[self.type]
            pygame.draw.circle(screen, color, (self.x * CELL_SIZE + CELL_SIZE // 2, 
                                              self.y * CELL_SIZE + CELL_SIZE // 2), 
                             CELL_SIZE // 3)

class Enemy:
    def __init__(self, x, y, speed=2):
        self.x = x
        self.y = y
        self.speed = speed
        self.direction = random.choice(['UP', 'DOWN', 'LEFT', 'RIGHT'])
        self.move_counter = 0
        
    def move(self, maze):
        self.move_counter += 1
        if self.move_counter < self.speed:
            return
            
        self.move_counter = 0
        old_x, old_y = self.x, self.y
        
        # Try to move in current direction
        if self.direction == 'UP':
            new_y = self.y - 1
            if new_y >= 0 and maze[new_y][self.x] != 1:
                self.y = new_y
            else:
                self.direction = random.choice(['DOWN', 'LEFT', 'RIGHT'])
        elif self.direction == 'DOWN':
            new_y = self.y + 1
            if new_y < len(maze) and maze[new_y][self.x] != 1:
                self.y = new_y
            else:
                self.direction = random.choice(['UP', 'LEFT', 'RIGHT'])
        elif self.direction == 'LEFT':
            new_x = self.x - 1
            if new_x >= 0 and maze[self.y][new_x] != 1:
                self.x = new_x
            else:
                self.direction = random.choice(['UP', 'DOWN', 'RIGHT'])
        elif self.direction == 'RIGHT':
            new_x = self.x + 1
            if new_x < len(maze[0]) and maze[self.y][new_x] != 1:
                self.x = new_x
            else:
                self.direction = random.choice(['UP', 'DOWN', 'LEFT'])
                
    def draw(self, screen):
        pygame.draw.circle(screen, RED, 
                         (self.x * CELL_SIZE + CELL_SIZE // 2, 
                          self.y * CELL_SIZE + CELL_SIZE // 2), 
                         CELL_SIZE // 3)

class Player:
    def __init__(self, x, y):
        self.x = x
        self.y = y
        self.lives = 3
        self.score = 0
        self.speed_boost = False
        self.invincible = False
        self.score_multiplier = 1
        self.power_up_timers = {}
        
    def move(self, dx, dy, maze):
        new_x = self.x + dx
        new_y = self.y + dy
        
        if (0 <= new_x < len(maze[0]) and 
            0 <= new_y < len(maze) and 
            maze[new_y][new_x] != 1):
            self.x = new_x
            self.y = new_y
            return True
        return False
        
    def collect_powerup(self, powerup):
        if powerup.type == PowerUpType.SPEED:
            self.speed_boost = True
            self.power_up_timers[PowerUpType.SPEED] = powerup.duration
        elif powerup.type == PowerUpType.INVINCIBILITY:
            self.invincible = True
            self.power_up_timers[PowerUpType.INVINCIBILITY] = powerup.duration
        elif powerup.type == PowerUpType.SCORE_MULTIPLIER:
            self.score_multiplier = 2
            self.power_up_timers[PowerUpType.SCORE_MULTIPLIER] = powerup.duration
        elif powerup.type == PowerUpType.EXTRA_LIFE:
            self.lives += 1
            
    def update_powerups(self):
        for powerup_type in list(self.power_up_timers.keys()):
            self.power_up_timers[powerup_type] -= 1
            if self.power_up_timers[powerup_type] <= 0:
                del self.power_up_timers[powerup_type]
                if powerup_type == PowerUpType.SPEED:
                    self.speed_boost = False
                elif powerup_type == PowerUpType.INVINCIBILITY:
                    self.invincible = False
                elif powerup_type == PowerUpType.SCORE_MULTIPLIER:
                    self.score_multiplier = 1
                    
    def draw(self, screen):
        color = PURPLE if self.invincible else BLUE
        pygame.draw.circle(screen, color, 
                         (self.x * CELL_SIZE + CELL_SIZE // 2, 
                          self.y * CELL_SIZE + CELL_SIZE // 2), 
                         CELL_SIZE // 3)

class MazeGame:
    def __init__(self):
        self.screen = pygame.display.set_mode((SCREEN_WIDTH, SCREEN_HEIGHT))
        pygame.display.set_caption("Maze Adventure")
        self.clock = pygame.time.Clock()
        self.font = pygame.font.Font(None, 36)
        self.small_font = pygame.font.Font(None, 24)
        self.state = GameState.MENU
        self.current_level = 1
        self.max_level = 3
        self.init_game()
        
    def init_game(self):
        self.player = None
        self.enemies = []
        self.powerups = []
        self.coins = []
        self.maze = []
        self.goal = None
        self.time_left = 60
        self.frame_count = 0
        
    def create_maze(self, level):
        # Different mazes for each level
        if level == 1:
            maze = [
                [1,1,1,1,1,1,1,1,1,1,1,1,1,1,1],
                [1,0,0,0,1,0,0,0,0,0,1,0,0,0,1],
                [1,0,1,0,1,0,1,1,1,0,1,0,1,0,1],
                [1,0,1,0,0,0,0,0,1,0,0,0,1,0,1],
                [1,0,1,1,1,1,1,0,1,1,1,1,1,0,1],
                [1,0,0,0,0,0,0,0,0,0,0,0,0,0,1],
                [1,1,1,0,1,1,1,1,1,1,1,0,1,1,1],
                [1,0,0,0,0,0,1,0,1,0,0,0,0,0,1],
                [1,0,1,1,1,0,1,0,1,0,1,1,1,0,1],
                [1,0,0,0,1,0,0,0,0,0,1,0,0,0,1],
                [1,1,1,1,1,1,1,1,1,1,1,1,1,1,1],
            ]
        elif level == 2:
            maze = [
                [1,1,1,1,1,1,1,1,1,1,1,1,1,1,1],
                [1,0,0,0,0,0,0,1,0,0,0,0,0,0,1],
                [1,0,1,1,1,1,0,1,0,1,1,1,1,0,1],
                [1,0,1,0,0,0,0,0,0,0,0,0,1,0,1],
                [1,0,1,0,1,1,1,1,1,1,1,0,1,0,1],
                [1,0,0,0,0,0,0,0,0,0,0,0,0,0,1],
                [1,0,1,1,1,0,1,1,1,0,1,1,1,0,1],
                [1,0,1,0,0,0,1,0,1,0,0,0,1,0,1],
                [1,0,1,0,1,1,1,0,1,1,1,0,1,0,1],
                [1,0,0,0,0,0,0,0,0,0,0,0,0,0,1],
                [1,1,1,1,1,1,1,1,1,1,1,1,1,1,1],
            ]
        else:
            maze = [
                [1,1,1,1,1,1,1,1,1,1,1,1,1,1,1],
                [1,0,0,0,1,0,0,0,0,0,1,0,0,0,1],
                [1,0,1,0,1,0,1,1,1,0,1,0,1,0,1],
                [1,0,1,0,0,0,1,0,1,0,0,0,1,0,1],
                [1,0,1,1,1,0,1,0,1,0,1,1,1,0,1],
                [1,0,0,0,1,0,0,0,1,0,1,0,0,0,1],
                [1,1,1,0,1,1,1,0,1,1,1,0,1,1,1],
                [1,0,0,0,0,0,0,0,0,0,0,0,0,0,1],
                [1,0,1,1,1,0,1,1,1,0,1,1,1,0,1],
                [1,0,0,0,0,0,0,0,0,0,0,0,0,0,1],
                [1,1,1,1,1,1,1,1,1,1,1,1,1,1,1],
            ]
        return maze
        
    def load_level(self, level):
        self.maze = self.create_maze(level)
        self.player = Player(1, 1)
        self.goal = (len(self.maze[0]) - 2, len(self.maze) - 2)
        
        # Add enemies (more enemies in higher levels)
        self.enemies = []
        num_enemies = level + 1
        for _ in range(num_enemies):
            while True:
                x = random.randint(3, len(self.maze[0]) - 4)
                y = random.randint(3, len(self.maze) - 4)
                if self.maze[y][x] == 0:
                    self.enemies.append(Enemy(x, y, speed=4-level))
                    break
                    
        # Add power-ups
        self.powerups = []
        num_powerups = 3 + level
        for _ in range(num_powerups):
            while True:
                x = random.randint(1, len(self.maze[0]) - 2)
                y = random.randint(1, len(self.maze) - 2)
                if self.maze[y][x] == 0 and (x, y) != self.goal:
                    powerup_type = random.choice(list(PowerUpType))
                    self.powerups.append(PowerUp(x, y, powerup_type))
                    break
                    
        # Add coins
        self.coins = []
        for y in range(len(self.maze)):
            for x in range(len(self.maze[0])):
                if self.maze[y][x] == 0 and random.random() < 0.2:
                    if (x, y) != (1, 1) and (x, y) != self.goal:
                        self.coins.append((x, y))
                        
        self.time_left = 60 + (level * 20)
        self.frame_count = 0
        
    def draw_menu(self):
        self.screen.fill(BLACK)
        title = self.font.render("MAZE ADVENTURE", True, YELLOW)
        self.screen.blit(title, (SCREEN_WIDTH // 2 - title.get_width() // 2, 150))
        
        instructions = [
            "Arrow Keys - Move",
            "P - Pause",
            "Collect coins and power-ups!",
            "Avoid red enemies!",
            "Reach the green goal!",
            "",
            "Press SPACE to Start"
        ]
        
        y = 250
        for instruction in instructions:
            text = self.small_font.render(instruction, True, WHITE)
            self.screen.blit(text, (SCREEN_WIDTH // 2 - text.get_width() // 2, y))
            y += 30
            
    def draw_game(self):
        self.screen.fill(BLACK)
        
        # Draw maze
        for y in range(len(self.maze)):
            for x in range(len(self.maze[0])):
                rect = pygame.Rect(x * CELL_SIZE, y * CELL_SIZE, CELL_SIZE, CELL_SIZE)
                if self.maze[y][x] == 1:
                    pygame.draw.rect(self.screen, GRAY, rect)
                    pygame.draw.rect(self.screen, WHITE, rect, 1)
                    
        # Draw goal
        pygame.draw.rect(self.screen, GREEN, 
                        (self.goal[0] * CELL_SIZE, self.goal[1] * CELL_SIZE, 
                         CELL_SIZE, CELL_SIZE))
        
        # Draw coins
        for coin_x, coin_y in self.coins:
            pygame.draw.circle(self.screen, YELLOW, 
                             (coin_x * CELL_SIZE + CELL_SIZE // 2, 
                              coin_y * CELL_SIZE + CELL_SIZE // 2), 
                             CELL_SIZE // 6)
        
        # Draw power-ups
        for powerup in self.powerups:
            if powerup.active:
                powerup.draw(self.screen)
        
        # Draw enemies
        for enemy in self.enemies:
            enemy.draw(self.screen)
        
        # Draw player
        self.player.draw(self.screen)
        
        # Draw HUD
        score_text = self.font.render(f"Score: {self.player.score}", True, WHITE)
        lives_text = self.font.render(f"Lives: {self.player.lives}", True, RED)
        level_text = self.font.render(f"Level: {self.current_level}", True, YELLOW)
        time_text = self.font.render(f"Time: {self.time_left}", True, WHITE)
        
        self.screen.blit(score_text, (10, SCREEN_HEIGHT - 40))
        self.screen.blit(lives_text, (200, SCREEN_HEIGHT - 40))
        self.screen.blit(level_text, (400, SCREEN_HEIGHT - 40))
        self.screen.blit(time_text, (600, SCREEN_HEIGHT - 40))
        
        # Draw active power-ups
        y_offset = 10
        if self.player.speed_boost:
            boost_text = self.small_font.render("SPEED BOOST!", True, YELLOW)
            self.screen.blit(boost_text, (10, y_offset))
            y_offset += 25
        if self.player.invincible:
            inv_text = self.small_font.render("INVINCIBLE!", True, PURPLE)
            self.screen.blit(inv_text, (10, y_offset))
            y_offset += 25
        if self.player.score_multiplier > 1:
            mult_text = self.small_font.render("2X SCORE!", True, ORANGE)
            self.screen.blit(mult_text, (10, y_offset))
            
    def draw_pause(self):
        overlay = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT))
        overlay.set_alpha(128)
        overlay.fill(BLACK)
        self.screen.blit(overlay, (0, 0))
        
        pause_text = self.font.render("PAUSED", True, WHITE)
        self.screen.blit(pause_text, (SCREEN_WIDTH // 2 - pause_text.get_width() // 2, 
                                     SCREEN_HEIGHT // 2 - 50))
        resume_text = self.small_font.render("Press P to Resume", True, WHITE)
        self.screen.blit(resume_text, (SCREEN_WIDTH // 2 - resume_text.get_width() // 2, 
                                      SCREEN_HEIGHT // 2 + 20))
        
    def draw_level_complete(self):
        self.screen.fill(BLACK)
        complete_text = self.font.render("LEVEL COMPLETE!", True, GREEN)
        self.screen.blit(complete_text, (SCREEN_WIDTH // 2 - complete_text.get_width() // 2, 200))
        
        score_text = self.font.render(f"Score: {self.player.score}", True, WHITE)
        self.screen.blit(score_text, (SCREEN_WIDTH // 2 - score_text.get_width() // 2, 280))
        
        next_text = self.small_font.render("Press SPACE for Next Level", True, WHITE)
        self.screen.blit(next_text, (SCREEN_WIDTH // 2 - next_text.get_width() // 2, 350))
        
    def draw_game_over(self):
        self.screen.fill(BLACK)
        over_text = self.font.render("GAME OVER!", True, RED)
        self.screen.blit(over_text, (SCREEN_WIDTH // 2 - over_text.get_width() // 2, 200))
        
        score_text = self.font.render(f"Final Score: {self.player.score}", True, WHITE)
        self.screen.blit(score_text, (SCREEN_WIDTH // 2 - score_text.get_width() // 2, 280))
        
        restart_text = self.small_font.render("Press SPACE to Restart", True, WHITE)
        self.screen.blit(restart_text, (SCREEN_WIDTH // 2 - restart_text.get_width() // 2, 350))
        
    def draw_victory(self):
        self.screen.fill(BLACK)
        victory_text = self.font.render("VICTORY!", True, YELLOW)
        self.screen.blit(victory_text, (SCREEN_WIDTH // 2 - victory_text.get_width() // 2, 150))
        
        congrats_text = self.small_font.render("You completed all levels!", True, GREEN)
        self.screen.blit(congrats_text, (SCREEN_WIDTH // 2 - congrats_text.get_width() // 2, 230))
        
        score_text = self.font.render(f"Final Score: {self.player.score}", True, WHITE)
        self.screen.blit(score_text, (SCREEN_WIDTH // 2 - score_text.get_width() // 2, 300))
        
        restart_text = self.small_font.render("Press SPACE to Play Again", True, WHITE)
        self.screen.blit(restart_text, (SCREEN_WIDTH // 2 - restart_text.get_width() // 2, 370))
        
    def update(self):
        if self.state == GameState.PLAYING:
            self.frame_count += 1
            
            # Update timer
            if self.frame_count % FPS == 0:
                self.time_left -= 1
                if self.time_left <= 0:
                    self.player.lives -= 1
                    if self.player.lives <= 0:
                        self.state = GameState.GAME_OVER
                    else:
                        self.load_level(self.current_level)
                        
            # Update power-ups
            self.player.update_powerups()
            
            # Move enemies
            for enemy in self.enemies:
                enemy.move(self.maze)
                
                # Check collision with player
                if enemy.x == self.player.x and enemy.y == self.player.y:
                    if not self.player.invincible:
                        self.player.lives -= 1
                        if self.player.lives <= 0:
                            self.state = GameState.GAME_OVER
                        else:
                            self.player.x, self.player.y = 1, 1
                            
            # Check coin collection
            if (self.player.x, self.player.y) in self.coins:
                self.coins.remove((self.player.x, self.player.y))
                self.player.score += 10 * self.player.score_multiplier
                
            # Check power-up collection
            for powerup in self.powerups:
                if powerup.active and powerup.x == self.player.x and powerup.y == self.player.y:
                    powerup.active = False
                    self.player.collect_powerup(powerup)
                    self.player.score += 25 * self.player.score_multiplier
                    
            # Check goal
            if (self.player.x, self.player.y) == self.goal:
                bonus = self.time_left * 5
                self.player.score += 100 + bonus
                if self.current_level >= self.max_level:
                    self.state = GameState.VICTORY
                else:
                    self.state = GameState.LEVEL_COMPLETE
                    
    def handle_input(self):
        keys = pygame.key.get_pressed()
        
        if self.state == GameState.PLAYING:
            movement_delay = 5 if self.player.speed_boost else 10
            if self.frame_count % movement_delay == 0:
                if keys[pygame.K_UP]:
                    self.player.move(0, -1, self.maze)
                elif keys[pygame.K_DOWN]:
                    self.player.move(0, 1, self.maze)
                elif keys[pygame.K_LEFT]:
                    self.player.move(-1, 0, self.maze)
                elif keys[pygame.K_RIGHT]:
                    self.player.move(1, 0, self.maze)
                    
    def run(self):
        running = True
        
        while running:
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    running = False
                    
                if event.type == pygame.KEYDOWN:
                    if event.key == pygame.K_ESCAPE:
                        running = False
                        
                    if self.state == GameState.MENU:
                        if event.key == pygame.K_SPACE:
                            self.current_level = 1
                            self.load_level(self.current_level)
                            self.state = GameState.PLAYING
                            
                    elif self.state == GameState.PLAYING:
                        if event.key == pygame.K_p:
                            self.state = GameState.PAUSED
                            
                    elif self.state == GameState.PAUSED:
                        if event.key == pygame.K_p:
                            self.state = GameState.PLAYING
                            
                    elif self.state == GameState.LEVEL_COMPLETE:
                        if event.key == pygame.K_SPACE:
                            self.current_level += 1
                            self.load_level(self.current_level)
                            self.state = GameState.PLAYING
                            
                    elif self.state == GameState.GAME_OVER or self.state == GameState.VICTORY:
                        if event.key == pygame.K_SPACE:
                            self.init_game()
                            self.state = GameState.MENU
                            
            self.handle_input()
            self.update()
            
            # Draw
            if self.state == GameState.MENU:
                self.draw_menu()
            elif self.state == GameState.PLAYING:
                self.draw_game()
            elif self.state == GameState.PAUSED:
                self.draw_game()
                self.draw_pause()
            elif self.state == GameState.LEVEL_COMPLETE:
                self.draw_level_complete()
            elif self.state == GameState.GAME_OVER:
                self.draw_game_over()
            elif self.state == GameState.VICTORY:
                self.draw_victory()
                
            pygame.display.flip()
            self.clock.tick(FPS)
            
        pygame.quit()
        sys.exit()

if __name__ == "__main__":
    game = MazeGame()
    game.run()
