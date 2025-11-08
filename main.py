import pygame
import sys
import random
import math

pygame.init()

WIDTH, HEIGHT = 480, 640
screen = pygame.display.set_mode((WIDTH, HEIGHT))
pygame.display.set_caption("Casino Coin Push Deluxe")
clock = pygame.time.Clock()

try:
    FONT = pygame.font.SysFont("meiryo", 20)
except:
    FONT = pygame.font.SysFont(None, 20)

# --- 台設定 ---
PLATFORM_LEFT = 30
PLATFORM_RIGHT = WIDTH - 30
PLATFORM_TOP = 300
PLATFORM_DEPTH = 200
PLATFORM_FRONT = PLATFORM_TOP + PLATFORM_DEPTH

EDGE_ALLOW = 18
DROP_LINE = 580

COIN_RADIUS = 18
GRAVITY = 1.45  # 重く

# --- 押し棒 ---
PUSH_WIDTH = (PLATFORM_RIGHT - PLATFORM_LEFT) - 4
PUSH_HEIGHT = 18
push_x = PLATFORM_LEFT + 2
push_start_y = PLATFORM_TOP - 80
push_y = float(push_start_y)
push_target_y = PLATFORM_TOP - 8
push_speed = 0.35
push_dir = 1  # 1 = 下がる, -1 = 上がる

# --- プレイヤー操作 ---
drop_x = (PLATFORM_LEFT + PLATFORM_RIGHT) // 2
drop_y = 80
DROP_SPEED = 6

# --- 制限 ---
drops_this_cycle = 0
MAX_DROPS_PER_CYCLE = 5
going_down = False  # 棒が下がっている状態の検出


# === クラス ===
class Coin:
    def __init__(self, x, y, falling=True):
        self.x = float(x)
        self.y = float(y)
        self.vx = 0.0
        self.vy = 0.0
        self.falling = falling
        self.on_platform = not falling

    def update(self):
        if self.falling:
            self.vy += GRAVITY
            self.y += self.vy
            self.x += self.vx
            # 台に乗る
            if PLATFORM_LEFT < self.x < PLATFORM_RIGHT and PLATFORM_TOP <= self.y + COIN_RADIUS < PLATFORM_FRONT:
                self.y = PLATFORM_TOP - COIN_RADIUS
                self.vy = 0
                self.falling = False
                self.on_platform = True
        else:
            self.x += self.vx
            self.vx *= 0.9
            # 手前まで来たら落ちる
            if self.y + COIN_RADIUS >= PLATFORM_FRONT + EDGE_ALLOW:
                self.falling = True
                self.on_platform = False
                self.vy = 3.2
        # 壁
        if self.x - COIN_RADIUS < PLATFORM_LEFT:
            self.x = PLATFORM_LEFT + COIN_RADIUS
        if self.x + COIN_RADIUS > PLATFORM_RIGHT:
            self.x = PLATFORM_RIGHT - COIN_RADIUS

    def draw(self, surf):
        # 金色のグラデーション
        pygame.draw.circle(surf, (245, 220, 60), (int(self.x), int(self.y)), COIN_RADIUS)
        pygame.draw.circle(surf, (255, 255, 230), (int(self.x - 5), int(self.y - 6)), 5)
        pygame.draw.circle(surf, (180, 140, 30), (int(self.x), int(self.y)), COIN_RADIUS, 2)


# --- コイン押し処理 ---
def push_line(coins, base_coin, amount):
    same = [c for c in coins if not c.falling and abs(c.x - base_coin.x) < COIN_RADIUS * 1.25]
    same.sort(key=lambda c: c.y)
    started = False
    for c in same:
        if c is base_coin or started:
            c.y += amount
            if c.y + COIN_RADIUS >= PLATFORM_FRONT + EDGE_ALLOW:
                c.y = PLATFORM_FRONT + EDGE_ALLOW + 1
                c.falling = True
                c.on_platform = False
                c.vy = 3.2
            started = True


def separate_coins(coins):
    on_plate = [c for c in coins if not c.falling]
    for i in range(len(on_plate)):
        for j in range(i + 1, len(on_plate)):
            a, b = on_plate[i], on_plate[j]
            dx, dy = b.x - a.x, b.y - a.y
            dist = math.hypot(dx, dy)
            min_dist = COIN_RADIUS * 2 - 1
            if dist > 0 and dist < min_dist:
                overlap = (min_dist - dist) / 2
                nx, ny = dx / dist, dy / dist
                a.x -= nx * overlap * 0.4
                a.y -= ny * overlap * 1.0
                b.x += nx * overlap * 0.4
                b.y += ny * overlap * 1.0


def make_initial_coins():
    coins = []
    cols = 6
    for i in range(cols):
        base_x = PLATFORM_LEFT + 45 + i * 55 + random.randint(-6, 6)
        for j in range(random.randint(2, 4)):  # 2〜4段
            y = PLATFORM_TOP - COIN_RADIUS - 2 + (COIN_RADIUS * 2 + 4) * j
            if y + COIN_RADIUS < PLATFORM_FRONT:
                coins.append(Coin(base_x, y, falling=False))
    return coins


coins = make_initial_coins()
score = 0
spawn_cool = 0

# === メインループ ===
running = True
while running:
    keys = pygame.key.get_pressed()
    if keys[pygame.K_LEFT]:
        drop_x -= DROP_SPEED
    if keys[pygame.K_RIGHT]:
        drop_x += DROP_SPEED
    drop_x = max(PLATFORM_LEFT + COIN_RADIUS, min(PLATFORM_RIGHT - COIN_RADIUS, drop_x))

    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            running = False
        elif event.type == pygame.KEYDOWN:
            if event.key == pygame.K_SPACE and spawn_cool == 0:
                if drops_this_cycle < MAX_DROPS_PER_CYCLE:
                    coins.append(Coin(drop_x, drop_y, falling=True))
                    spawn_cool = 10
                    drops_this_cycle += 1

    if spawn_cool > 0:
        spawn_cool -= 1

    # 棒の上下（上→下→上で1往復）
    push_y += push_speed * push_dir
    if push_dir == 1 and push_y >= push_target_y:
        push_y = push_target_y
        push_dir = -1
        going_down = True
    elif push_dir == -1 and push_y <= push_start_y:
        push_y = push_start_y
        push_dir = 1
        if going_down:  # 下がってから上がり切った＝1往復完了
            going_down = False
            drops_this_cycle = 0

    # コイン処理
    for c in coins:
        c.update()

    # 棒とコインの当たり
    pusher_rect = pygame.Rect(int(push_x), int(push_y), PUSH_WIDTH, PUSH_HEIGHT)
    for c in coins:
        if not c.falling and pusher_rect.collidepoint(c.x, c.y):
            push_line(coins, c, 2.3)

    separate_coins(coins)

    # 落下スコア
    fallen = [c for c in coins if c.y - COIN_RADIUS > HEIGHT]
    for f in fallen:
        coins.remove(f)
        score += 1

    # --- 描画 ---
    screen.fill((10, 35, 25))
    # 外枠の金縁
    pygame.draw.rect(screen, (220, 190, 70), (8, 8, WIDTH - 16, HEIGHT - 16), 6)
    # 内側に濃い緑のフェルト風
    pygame.draw.rect(screen, (20, 70, 40), (14, 14, WIDTH - 28, HEIGHT - 28))

    # 台に赤系グラデーション
    for i in range(PLATFORM_DEPTH):
        ratio = i / PLATFORM_DEPTH
        color = (180 + int(40 * ratio), 50, 40 + int(20 * ratio))
        pygame.draw.rect(screen, color,
                         (PLATFORM_LEFT, PLATFORM_TOP + i, PLATFORM_RIGHT - PLATFORM_LEFT, 1))

    # 落下ライン
    pygame.draw.line(screen, (255, 120, 120), (0, DROP_LINE), (WIDTH, DROP_LINE), 3)

    for c in coins:
        c.draw(screen)

    # 押し棒に光沢
    pygame.draw.rect(screen, (200, 200, 210),
                     (int(push_x), int(push_y), PUSH_WIDTH, PUSH_HEIGHT), border_radius=8)
    pygame.draw.rect(screen, (255, 255, 255),
                     (int(push_x), int(push_y), PUSH_WIDTH, 3), border_radius=8)

    # 落とす位置ガイド
    pygame.draw.circle(screen, (255, 255, 255), (int(drop_x), drop_y - 20), 5)

    # テキスト
    screen.blit(FONT.render(f"Score: {score}", True, (255, 255, 255)), (20, 20))
    screen.blit(FONT.render("←→で位置  SPACEで落とす", True, (255, 255, 255)), (20, 44))
    screen.blit(FONT.render(f"この往復で落とせる数: {MAX_DROPS_PER_CYCLE - drops_this_cycle}", True, (255, 240, 200)), (20, 68))

    pygame.display.flip()
    clock.tick(60)

pygame.quit()
sys.exit()
