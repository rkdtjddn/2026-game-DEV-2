import random
import sys
import pygame

# ---------- 설정 ----------
WIDTH, HEIGHT = 800, 600
FPS = 60

BLACK = (10, 12, 25)
WHITE = (240, 245, 255)
CYAN = (70, 220, 255)
YELLOW = (255, 220, 90)
RED = (255, 90, 100)
PURPLE = (180, 120, 255)

pygame.init()
screen = pygame.display.set_mode((WIDTH, HEIGHT))
pygame.display.set_caption("별빛 슈팅")
clock = pygame.time.Clock()

font = pygame.font.SysFont("malgungothic", 26)
big_font = pygame.font.SysFont("malgungothic", 52, bold=True)


def draw_text(text, use_font, color, x, y, center=False):
    image = use_font.render(text, True, color)
    rect = image.get_rect()
    if center:
        rect.center = (x, y)
    else:
        rect.topleft = (x, y)
    screen.blit(image, rect)


class Player:
    def __init__(self):
        self.x = WIDTH // 2
        self.y = HEIGHT - 75
        self.speed = 6
        self.hp = 3
        self.last_shot = 0
        self.invulnerable_until = 0

    def update(self, keys):
        dx = keys[pygame.K_RIGHT] - keys[pygame.K_LEFT]
        dy = keys[pygame.K_DOWN] - keys[pygame.K_UP]
        self.x += dx * self.speed
        self.y += dy * self.speed
        self.x = max(25, min(WIDTH - 25, self.x))
        self.y = max(35, min(HEIGHT - 35, self.y))

    def shoot(self, bullets):
        now = pygame.time.get_ticks()
        if now - self.last_shot >= 180:
            bullets.append(Bullet(self.x, self.y - 22))
            self.last_shot = now

    def draw(self):
        # 피격 직후에는 잠깐 깜빡임
        if pygame.time.get_ticks() < self.invulnerable_until:
            if pygame.time.get_ticks() // 100 % 2 == 0:
                return

        points = [
            (self.x, self.y - 24),
            (self.x - 20, self.y + 20),
            (self.x, self.y + 11),
            (self.x + 20, self.y + 20),
        ]
        pygame.draw.polygon(screen, CYAN, points)
        pygame.draw.polygon(screen, WHITE, points, 2)
        pygame.draw.circle(screen, YELLOW, (self.x, self.y + 5), 4)


class Bullet:
    def __init__(self, x, y):
        self.x = x
        self.y = y
        self.speed = 10
        self.rect = pygame.Rect(x - 3, y - 10, 6, 16)

    def update(self):
        self.y -= self.speed
        self.rect.center = (self.x, self.y)

    def draw(self):
        pygame.draw.rect(screen, YELLOW, self.rect, border_radius=3)


class Enemy:
    def __init__(self, level):
        self.x = random.randint(30, WIDTH - 30)
        self.y = random.randint(-150, -40)
        self.radius = random.randint(15, 23)
        self.speed = random.uniform(2.0, 3.3) + level * 0.18
        self.drift = random.choice([-1, 1]) * random.uniform(0.4, 1.2)
        self.hp = 2 if level >= 3 and random.random() < 0.25 else 1
        self.rect = pygame.Rect(
            self.x - self.radius, self.y - self.radius,
            self.radius * 2, self.radius * 2
        )

    def update(self):
        self.y += self.speed
        self.x += self.drift

        if self.x < self.radius or self.x > WIDTH - self.radius:
            self.drift *= -1

        self.rect.center = (int(self.x), int(self.y))

    def draw(self):
        color = PURPLE if self.hp > 1 else RED
        pygame.draw.circle(screen, color, (int(self.x), int(self.y)), self.radius)
        pygame.draw.circle(
            screen, WHITE, (int(self.x), int(self.y)),
            self.radius, 2
        )
        pygame.draw.circle(
            screen, BLACK,
            (int(self.x - 5), int(self.y - 3)), 3
        )
        pygame.draw.circle(
            screen, BLACK,
            (int(self.x + 5), int(self.y - 3)), 3
        )


def reset_game():
    return {
        "player": Player(),
        "bullets": [],
        "enemies": [],
        "score": 0,
        "level": 1,
        "spawn_timer": 0,
        "state": "playing",
        "stars": [
            [random.randint(0, WIDTH), random.randint(0, HEIGHT),
             random.randint(1, 3)]
            for _ in range(70)
        ],
    }


def draw_background(stars):
    screen.fill(BLACK)
    for star in stars:
        star[1] += star[2]
        if star[1] > HEIGHT:
            star[0] = random.randint(0, WIDTH)
            star[1] = 0
        pygame.draw.circle(
            screen, (100, 115, 155),
            (star[0], star[1]), star[2] // 2 + 1
        )


game = reset_game()
running = True

while running:
    clock.tick(FPS)
    now = pygame.time.get_ticks()

    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            running = False

        if event.type == pygame.KEYDOWN:
            if event.key == pygame.K_ESCAPE:
                running = False
            if game["state"] == "game_over" and event.key == pygame.K_r:
                game = reset_game()

    draw_background(game["stars"])

    if game["state"] == "playing":
        keys = pygame.key.get_pressed()
        player = game["player"]

        player.update(keys)
        if keys[pygame.K_SPACE]:
            player.shoot(game["bullets"])

        # 적 생성
        game["spawn_timer"] += 1
        spawn_delay = max(18, 48 - game["level"] * 3)
        if game["spawn_timer"] >= spawn_delay:
            game["enemies"].append(Enemy(game["level"]))
            game["spawn_timer"] = 0

        # 탄환 이동 및 화면 밖 제거
        for bullet in game["bullets"]:
            bullet.update()
        game["bullets"] = [
            bullet for bullet in game["bullets"] if bullet.y > -20
        ]

        # 적 이동 및 화면 아래로 지나간 적 처리
        for enemy in game["enemies"]:
            enemy.update()
            if enemy.y - enemy.radius > HEIGHT:
                enemy.y = HEIGHT + 100
                player.hp -= 1
                player.invulnerable_until = now + 900

        game["enemies"] = [
            enemy for enemy in game["enemies"] if enemy.y < HEIGHT + 120
        ]

        # 탄환과 적 충돌
        for bullet in game["bullets"][:]:
            for enemy in game["enemies"][:]:
                if bullet.rect.colliderect(enemy.rect):
                    if bullet in game["bullets"]:
                        game["bullets"].remove(bullet)
                    enemy.hp -= 1
                    if enemy.hp <= 0:
                        if enemy in game["enemies"]:
                            game["enemies"].remove(enemy)
                        game["score"] += 10
                    break

        # 적과 플레이어 충돌
        if now >= player.invulnerable_until:
            player_rect = pygame.Rect(player.x - 16, player.y - 16, 32, 32)
            for enemy in game["enemies"][:]:
                if player_rect.colliderect(enemy.rect):
                    game["enemies"].remove(enemy)
                    player.hp -= 1
                    player.invulnerable_until = now + 1000
                    break

        game["level"] = 1 + game["score"] // 100

        # 화면 그리기
        for bullet in game["bullets"]:
            bullet.draw()
        for enemy in game["enemies"]:
            enemy.draw()
        player.draw()

        draw_text(f"점수: {game['score']}", font, WHITE, 18, 14)
        draw_text(f"레벨: {game['level']}", font, WHITE, 18, 48)
        draw_text(f"생명: {'♥ ' * max(0, player.hp)}", font, RED, WIDTH - 145, 14)

        if player.hp <= 0:
            game["state"] = "game_over"

    else:
        draw_text("게임 오버", big_font, RED, WIDTH // 2, HEIGHT // 2 - 55, True)
        draw_text(
            f"최종 점수: {game['score']}",
            font, WHITE, WIDTH // 2, HEIGHT // 2 + 5, True
        )
        draw_text(
            "R 키를 눌러 다시 시작",
            font, CYAN, WIDTH // 2, HEIGHT // 2 + 48, True
        )

    pygame.display.flip()

pygame.quit()
sys.exit()