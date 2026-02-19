import pygame
import random
import heapq
import time
import json
import os
from copy import deepcopy
from enum import Enum

# Initialize Pygame
pygame.init()

# Constants
SCREEN_WIDTH = 800
SCREEN_HEIGHT = 700
TILE_SIZE = 120
GRID_SIZE = 3
PADDING = 20
GRID_X = (SCREEN_WIDTH - (TILE_SIZE * GRID_SIZE)) // 2
GRID_Y = 100
FPS = 60

# Colors
BLACK = (0, 0, 0)
WHITE = (255, 255, 255)
GRAY = (200, 200, 200)
DARK_GRAY = (100, 100, 100)
BLUE = (52, 152, 219)
GREEN = (46, 204, 113)
RED = (231, 76, 60)
YELLOW = (241, 196, 15)
PURPLE = (155, 89, 182)
ORANGE = (230, 126, 34)

class GameState(Enum):
    MENU = 1
    PLAYING = 2
    SOLVED = 3
    AUTO_SOLVING = 4
    LEADERBOARD = 5

class Difficulty(Enum):
    EASY = 10
    MEDIUM = 30
    HARD = 50

class PuzzleNode:
    def __init__(self, state, parent=None, move=None, depth=0):
        self.state = state
        self.parent = parent
        self.move = move
        self.depth = depth
        self.cost = depth + self.heuristic()
        
    def heuristic(self):
        # Manhattan distance heuristic
        distance = 0
        for i in range(GRID_SIZE):
            for j in range(GRID_SIZE):
                if self.state[i][j] != 0:
                    target_value = self.state[i][j]
                    target_row = (target_value - 1) // GRID_SIZE
                    target_col = (target_value - 1) % GRID_SIZE
                    distance += abs(i - target_row) + abs(j - target_col)
        return distance
        
    def __lt__(self, other):
        return self.cost < other.cost
        
    def __eq__(self, other):
        return self.state == other.state
        
    def __hash__(self):
        return hash(str(self.state))

class Puzzle8Game:
    def __init__(self):
        self.screen = pygame.display.set_mode((SCREEN_WIDTH, SCREEN_HEIGHT))
        pygame.display.set_caption("8-Puzzle Game")
        self.clock = pygame.time.Clock()
        self.font_large = pygame.font.Font(None, 48)
        self.font_medium = pygame.font.Font(None, 36)
        self.font_small = pygame.font.Font(None, 24)
        
        self.state = GameState.MENU
        self.difficulty = Difficulty.MEDIUM
        
        self.goal_state = [[1, 2, 3], [4, 5, 6], [7, 8, 0]]
        self.current_state = None
        self.empty_pos = None
        
        self.moves = 0
        self.start_time = 0
        self.elapsed_time = 0
        self.score = 0
        
        self.animation_progress = 0
        self.animating = False
        self.animation_from = None
        self.animation_to = None
        self.animation_tile = None
        
        self.solution_path = []
        self.auto_solve_index = 0
        self.auto_solve_delay = 0
        
        self.hint_available = 3
        self.hint_move = None
        
        self.leaderboard_file = "d:\\AI_LAB\\puzzle_8_leaderboard.json"
        self.leaderboard = self.load_leaderboard()
        
    def load_leaderboard(self):
        if os.path.exists(self.leaderboard_file):
            try:
                with open(self.leaderboard_file, 'r') as f:
                    return json.load(f)
            except:
                return []
        return []
        
    def save_leaderboard(self):
        try:
            with open(self.leaderboard_file, 'w') as f:
                json.dump(self.leaderboard, f)
        except:
            pass
            
    def add_to_leaderboard(self, name, score, moves, time):
        entry = {
            'name': name,
            'score': score,
            'moves': moves,
            'time': time,
            'difficulty': self.difficulty.name
        }
        self.leaderboard.append(entry)
        self.leaderboard.sort(key=lambda x: x['score'], reverse=True)
        self.leaderboard = self.leaderboard[:10]  # Keep top 10
        self.save_leaderboard()
        
    def create_solvable_puzzle(self, shuffles):
        state = deepcopy(self.goal_state)
        empty_row, empty_col = 2, 2
        
        moves = [(0, 1), (0, -1), (1, 0), (-1, 0)]
        
        for _ in range(shuffles):
            valid_moves = []
            for dr, dc in moves:
                new_row, new_col = empty_row + dr, empty_col + dc
                if 0 <= new_row < GRID_SIZE and 0 <= new_col < GRID_SIZE:
                    valid_moves.append((new_row, new_col))
                    
            new_row, new_col = random.choice(valid_moves)
            state[empty_row][empty_col] = state[new_row][new_col]
            state[new_row][new_col] = 0
            empty_row, empty_col = new_row, new_col
            
        return state, (empty_row, empty_col)
        
    def new_game(self):
        self.current_state, self.empty_pos = self.create_solvable_puzzle(self.difficulty.value)
        self.moves = 0
        self.start_time = time.time()
        self.elapsed_time = 0
        self.score = 0
        self.solution_path = []
        self.hint_available = 3
        self.hint_move = None
        self.animating = False
        self.state = GameState.PLAYING
        
    def get_empty_position(self):
        for i in range(GRID_SIZE):
            for j in range(GRID_SIZE):
                if self.current_state[i][j] == 0:
                    return (i, j)
        return None
        
    def is_valid_move(self, row, col):
        empty_row, empty_col = self.empty_pos
        return (abs(row - empty_row) == 1 and col == empty_col) or \
               (abs(col - empty_col) == 1 and row == empty_row)
               
    def make_move(self, row, col):
        if not self.is_valid_move(row, col):
            return False
            
        empty_row, empty_col = self.empty_pos
        
        # Start animation
        self.animation_from = (col * TILE_SIZE + GRID_X, row * TILE_SIZE + GRID_Y)
        self.animation_to = (empty_col * TILE_SIZE + GRID_X, empty_row * TILE_SIZE + GRID_Y)
        self.animation_tile = self.current_state[row][col]
        self.animation_progress = 0
        self.animating = True
        
        # Make the move
        self.current_state[empty_row][empty_col] = self.current_state[row][col]
        self.current_state[row][col] = 0
        self.empty_pos = (row, col)
        self.moves += 1
        self.hint_move = None
        
        return True
        
    def is_solved(self):
        return self.current_state == self.goal_state
        
    def solve_puzzle(self):
        """A* algorithm to solve the puzzle"""
        start_node = PuzzleNode(deepcopy(self.current_state))
        
        if start_node.state == self.goal_state:
            return []
            
        open_set = []
        heapq.heappush(open_set, start_node)
        closed_set = set()
        
        moves_direction = [(0, 1), (0, -1), (1, 0), (-1, 0)]
        
        while open_set:
            current = heapq.heappop(open_set)
            
            if current.state == self.goal_state:
                path = []
                while current.parent:
                    path.append(current.move)
                    current = current.parent
                return list(reversed(path))
                
            closed_set.add(current)
            
            # Find empty position
            empty_row, empty_col = None, None
            for i in range(GRID_SIZE):
                for j in range(GRID_SIZE):
                    if current.state[i][j] == 0:
                        empty_row, empty_col = i, j
                        break
                        
            # Generate children
            for dr, dc in moves_direction:
                new_row, new_col = empty_row + dr, empty_col + dc
                
                if 0 <= new_row < GRID_SIZE and 0 <= new_col < GRID_SIZE:
                    new_state = deepcopy(current.state)
                    new_state[empty_row][empty_col] = new_state[new_row][new_col]
                    new_state[new_row][new_col] = 0
                    
                    child = PuzzleNode(new_state, current, (new_row, new_col), current.depth + 1)
                    
                    if child not in closed_set:
                        heapq.heappush(open_set, child)
                        
        return None
        
    def get_hint(self):
        if self.hint_available > 0:
            solution = self.solve_puzzle()
            if solution and len(solution) > 0:
                self.hint_move = solution[0]
                self.hint_available -= 1
                return self.hint_move
        return None
        
    def auto_solve(self):
        self.solution_path = self.solve_puzzle()
        if self.solution_path:
            self.auto_solve_index = 0
            self.auto_solve_delay = 0
            self.state = GameState.AUTO_SOLVING
            
    def update(self):
        if self.state == GameState.PLAYING:
            self.elapsed_time = time.time() - self.start_time
            
            if self.animating:
                self.animation_progress += 0.15
                if self.animation_progress >= 1.0:
                    self.animating = False
                    
            if self.is_solved() and not self.animating:
                self.state = GameState.SOLVED
                # Calculate score
                time_bonus = max(0, 1000 - int(self.elapsed_time * 10))
                move_bonus = max(0, 500 - self.moves * 10)
                self.score = time_bonus + move_bonus + 500
                
        elif self.state == GameState.AUTO_SOLVING:
            if not self.animating:
                self.auto_solve_delay += 1
                if self.auto_solve_delay >= 30:  # Delay between moves
                    self.auto_solve_delay = 0
                    if self.auto_solve_index < len(self.solution_path):
                        row, col = self.solution_path[self.auto_solve_index]
                        self.make_move(row, col)
                        self.auto_solve_index += 1
                    else:
                        self.state = GameState.SOLVED
                        self.score = 0  # No score for auto-solve
            else:
                self.animation_progress += 0.15
                if self.animation_progress >= 1.0:
                    self.animating = False
                    
    def draw_tile(self, number, x, y, highlighted=False):
        if number == 0:
            return
            
        color = YELLOW if highlighted else BLUE
        pygame.draw.rect(self.screen, color, (x, y, TILE_SIZE - 5, TILE_SIZE - 5), border_radius=10)
        pygame.draw.rect(self.screen, WHITE, (x, y, TILE_SIZE - 5, TILE_SIZE - 5), 3, border_radius=10)
        
        text = self.font_large.render(str(number), True, WHITE)
        text_rect = text.get_rect(center=(x + TILE_SIZE // 2, y + TILE_SIZE // 2))
        self.screen.blit(text, text_rect)
        
    def draw_grid(self):
        # Draw background
        bg_rect = pygame.Rect(GRID_X - 10, GRID_Y - 10, 
                             TILE_SIZE * GRID_SIZE + 20, 
                             TILE_SIZE * GRID_SIZE + 20)
        pygame.draw.rect(self.screen, DARK_GRAY, bg_rect, border_radius=15)
        
        # Draw tiles
        for i in range(GRID_SIZE):
            for j in range(GRID_SIZE):
                tile_num = self.current_state[i][j]
                x = j * TILE_SIZE + GRID_X
                y = i * TILE_SIZE + GRID_Y
                
                # Highlight hint tile
                highlighted = self.hint_move and self.hint_move == (i, j)
                
                # Skip animated tile
                if self.animating and tile_num == self.animation_tile:
                    continue
                    
                self.draw_tile(tile_num, x, y, highlighted)
                
        # Draw animated tile
        if self.animating:
            from_x, from_y = self.animation_from
            to_x, to_y = self.animation_to
            current_x = from_x + (to_x - from_x) * self.animation_progress
            current_y = from_y + (to_y - from_y) * self.animation_progress
            self.draw_tile(self.animation_tile, int(current_x), int(current_y))
            
    def draw_hud(self):
        # Moves
        moves_text = self.font_medium.render(f"Moves: {self.moves}", True, WHITE)
        self.screen.blit(moves_text, (20, 20))
        
        # Time
        time_text = self.font_medium.render(f"Time: {int(self.elapsed_time)}s", True, WHITE)
        self.screen.blit(time_text, (SCREEN_WIDTH - 200, 20))
        
        # Hints
        hints_text = self.font_small.render(f"Hints: {self.hint_available}", True, YELLOW)
        self.screen.blit(hints_text, (SCREEN_WIDTH // 2 - 50, 60))
        
        # Difficulty
        diff_text = self.font_small.render(f"Difficulty: {self.difficulty.name}", True, GREEN)
        self.screen.blit(diff_text, (20, 60))
        
    def draw_menu(self):
        self.screen.fill(BLACK)
        
        title = self.font_large.render("8-PUZZLE GAME", True, YELLOW)
        self.screen.blit(title, (SCREEN_WIDTH // 2 - title.get_width() // 2, 100))
        
        # Difficulty selection
        y = 250
        diff_title = self.font_medium.render("Select Difficulty:", True, WHITE)
        self.screen.blit(diff_title, (SCREEN_WIDTH // 2 - diff_title.get_width() // 2, y))
        
        difficulties = [
            ("1. EASY (10 moves)", Difficulty.EASY, GREEN),
            ("2. MEDIUM (30 moves)", Difficulty.MEDIUM, YELLOW),
            ("3. HARD (50 moves)", Difficulty.HARD, RED)
        ]
        
        y += 60
        for text, diff, color in difficulties:
            if self.difficulty == diff:
                text = f"> {text} <"
            diff_text = self.font_small.render(text, True, color)
            self.screen.blit(diff_text, (SCREEN_WIDTH // 2 - diff_text.get_width() // 2, y))
            y += 40
            
        # Instructions
        instructions = [
            "",
            "SPACE - Start Game",
            "H - Get Hint (3 available)",
            "S - Auto Solve",
            "R - Reset Puzzle",
            "L - View Leaderboard",
            "ESC - Quit"
        ]
        
        y += 40
        for instruction in instructions:
            text = self.font_small.render(instruction, True, WHITE)
            self.screen.blit(text, (SCREEN_WIDTH // 2 - text.get_width() // 2, y))
            y += 30
            
    def draw_solved(self):
        overlay = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT))
        overlay.set_alpha(200)
        overlay.fill(BLACK)
        self.screen.blit(overlay, (0, 0))
        
        congrats = self.font_large.render("PUZZLE SOLVED!", True, GREEN)
        self.screen.blit(congrats, (SCREEN_WIDTH // 2 - congrats.get_width() // 2, 200))
        
        if self.score > 0:
            score_text = self.font_medium.render(f"Score: {self.score}", True, YELLOW)
            self.screen.blit(score_text, (SCREEN_WIDTH // 2 - score_text.get_width() // 2, 270))
            
            moves_text = self.font_small.render(f"Moves: {self.moves}", True, WHITE)
            time_text = self.font_small.render(f"Time: {int(self.elapsed_time)}s", True, WHITE)
            self.screen.blit(moves_text, (SCREEN_WIDTH // 2 - moves_text.get_width() // 2, 320))
            self.screen.blit(time_text, (SCREEN_WIDTH // 2 - time_text.get_width() // 2, 350))
        else:
            auto_text = self.font_small.render("(Auto-solved - No score)", True, GRAY)
            self.screen.blit(auto_text, (SCREEN_WIDTH // 2 - auto_text.get_width() // 2, 270))
            
        continue_text = self.font_small.render("Press SPACE to continue", True, WHITE)
        self.screen.blit(continue_text, (SCREEN_WIDTH // 2 - continue_text.get_width() // 2, 450))
        
    def draw_leaderboard(self):
        self.screen.fill(BLACK)
        
        title = self.font_large.render("LEADERBOARD", True, YELLOW)
        self.screen.blit(title, (SCREEN_WIDTH // 2 - title.get_width() // 2, 50))
        
        if not self.leaderboard:
            no_scores = self.font_medium.render("No scores yet!", True, WHITE)
            self.screen.blit(no_scores, (SCREEN_WIDTH // 2 - no_scores.get_width() // 2, 250))
        else:
            y = 150
            for i, entry in enumerate(self.leaderboard, 1):
                rank_text = f"{i}. {entry['name']}"
                score_text = f"{entry['score']} pts"
                details = f"({entry['moves']} moves, {int(entry['time'])}s, {entry['difficulty']})"
                
                rank = self.font_small.render(rank_text, True, WHITE)
                score = self.font_small.render(score_text, True, GREEN)
                detail = self.font_small.render(details, True, GRAY)
                
                self.screen.blit(rank, (100, y))
                self.screen.blit(score, (400, y))
                self.screen.blit(detail, (550, y))
                y += 40
                
        back_text = self.font_small.render("Press ESC to return", True, WHITE)
        self.screen.blit(back_text, (SCREEN_WIDTH // 2 - back_text.get_width() // 2, 600))
        
    def handle_click(self, pos):
        if self.state != GameState.PLAYING or self.animating:
            return
            
        x, y = pos
        col = (x - GRID_X) // TILE_SIZE
        row = (y - GRID_Y) // TILE_SIZE
        
        if 0 <= row < GRID_SIZE and 0 <= col < GRID_SIZE:
            self.make_move(row, col)
            
    def run(self):
        running = True
        
        while running:
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    running = False
                    
                if event.type == pygame.MOUSEBUTTONDOWN:
                    if event.button == 1:  # Left click
                        self.handle_click(event.pos)
                        
                if event.type == pygame.KEYDOWN:
                    if event.key == pygame.K_ESCAPE:
                        if self.state == GameState.LEADERBOARD:
                            self.state = GameState.MENU
                        else:
                            running = False
                            
                    if self.state == GameState.MENU:
                        if event.key == pygame.K_SPACE:
                            self.new_game()
                        elif event.key == pygame.K_1:
                            self.difficulty = Difficulty.EASY
                        elif event.key == pygame.K_2:
                            self.difficulty = Difficulty.MEDIUM
                        elif event.key == pygame.K_3:
                            self.difficulty = Difficulty.HARD
                        elif event.key == pygame.K_l:
                            self.state = GameState.LEADERBOARD
                            
                    elif self.state == GameState.PLAYING:
                        if event.key == pygame.K_h:
                            self.get_hint()
                        elif event.key == pygame.K_s:
                            self.auto_solve()
                        elif event.key == pygame.K_r:
                            self.new_game()
                            
                    elif self.state == GameState.SOLVED:
                        if event.key == pygame.K_SPACE:
                            if self.score > 0:
                                # Simple name input (you can enhance this)
                                self.add_to_leaderboard("Player", self.score, self.moves, self.elapsed_time)
                            self.state = GameState.MENU
                            
            self.update()
            
            # Draw
            self.screen.fill(BLACK)
            
            if self.state == GameState.MENU:
                self.draw_menu()
            elif self.state == GameState.LEADERBOARD:
                self.draw_leaderboard()
            elif self.state in [GameState.PLAYING, GameState.AUTO_SOLVING]:
                self.draw_grid()
                self.draw_hud()
                if self.state == GameState.AUTO_SOLVING:
                    solving_text = self.font_small.render("Auto-solving...", True, ORANGE)
                    self.screen.blit(solving_text, (SCREEN_WIDTH // 2 - solving_text.get_width() // 2, 
                                                   GRID_Y + TILE_SIZE * GRID_SIZE + 20))
            elif self.state == GameState.SOLVED:
                self.draw_grid()
                self.draw_solved()
                
            pygame.display.flip()
            self.clock.tick(FPS)
            
        pygame.quit()

if __name__ == "__main__":
    game = Puzzle8Game()
    game.run()
