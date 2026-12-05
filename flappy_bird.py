#!/usr/bin/env python3
"""
Flappy Bird clone for Raspberry Pi 5 + touchscreen (pygame 2.x).

* Runs fullscreen at the detected native resolution; every size, speed and
  force is derived from the screen height, so it scales to any display.
* Touchscreen taps (FINGERDOWN) and mouse clicks (MOUSEBUTTONDOWN) flap.
* Large red X button in the top-right corner quits (no keyboard needed).
* Only drawn shapes and solid colours, capped at 60 FPS.
* High score is stored in a plain text file (highscore.txt next to this script,
  or ~/.flappy_highscore.txt if the script folder is read-only).

Keyboard extras (optional): SPACE / UP / ENTER = flap, ESC / Q = quit.
"""

import math
import os
import random
import sys

import pygame

# --------------------------------------------------------------------------
# Settings
# --------------------------------------------------------------------------
FPS = 60
HIDE_CURSOR = True        # hide the mouse pointer (kiosk style)
TAP_DEBOUNCE = 0.08       # seconds; stops touch + emulated-mouse double taps
RESTART_DELAY = 0.6       # seconds before game-over screen accepts a tap
FLASH_TIME = 0.25         # white flash on crash

STATE_START, STATE_PLAYING, STATE_OVER = range(3)

# Colours
SKY = (112, 197, 207)
CLOUD = (236, 249, 250)
HILL = (140, 208, 150)
HILL_DARK = (118, 190, 132)
PIPE = (115, 191, 46)
PIPE_LIGHT = (156, 224, 84)
PIPE_DARK = (84, 148, 30)
OUTLINE = (58, 44, 36)
GRASS = (131, 214, 60)
GRASS_DARK = (104, 178, 44)
DIRT = (222, 216, 149)
BIRD = (248, 214, 60)
WING = (240, 160, 40)
BEAK = (232, 84, 40)
WHITE = (255, 255, 255)
BLACK = (0, 0, 0)
PANEL = (236, 228, 168)
RED = (214, 60, 50)
ORANGE = (252, 152, 40)


# --------------------------------------------------------------------------
# High score file helpers
# --------------------------------------------------------------------------
def score_file_path():
    try:
        base = os.path.dirname(os.path.abspath(__file__))
    except NameError:
        base = os.getcwd()
    if os.access(base, os.W_OK):
        return os.path.join(base, "highscore.txt")
    return os.path.join(os.path.expanduser("~"), ".flappy_highscore.txt")


def load_high_score(path):
    try:
        with open(path, "r") as f:
            return max(0, int(f.read().strip() or 0))
    except (OSError, ValueError):
        return 0


def save_high_score(path, value):
    tmp = path + ".tmp"
    try:
        with open(tmp, "w") as f:
            f.write(str(int(value)))
        os.replace(tmp, path)
    except OSError as exc:
        print("Could not save high score:", exc, file=sys.stderr)


# --------------------------------------------------------------------------
# Geometry helper
# --------------------------------------------------------------------------
def circle_hits_rect(cx, cy, r, rx, ry, rw, rh):
    nx = max(rx, min(cx, rx + rw))
    ny = max(ry, min(cy, ry + rh))
    dx, dy = cx - nx, cy - ny
    return dx * dx + dy * dy < r * r


# --------------------------------------------------------------------------
# Game
# --------------------------------------------------------------------------
class Game:
    def __init__(self):
        pygame.init()
        pygame.display.set_caption("Flappy Bird")
        try:
            self.screen = pygame.display.set_mode((0, 0), pygame.FULLSCREEN)
        except pygame.error:
            self.screen = pygame.display.set_mode((800, 480))
        self.W, self.H = self.screen.get_size()
        if HIDE_CURSOR:
            pygame.mouse.set_visible(False)

        self.clock = pygame.time.Clock()
        self.running = True
        self.last_tap = -1.0

        self._setup_scaling()
        self._build_assets()

        self.score_path = score_file_path()
        self.high = load_high_score(self.score_path)
        self.reset()

    # ---- setup -----------------------------------------------------------
    def _setup_scaling(self):
        W, H = self.W, self.H
        self.ground_h = int(H * 0.12)
        self.ground_y = H - self.ground_h
        self.grass_h = max(6, int(H * 0.03))
        self.stripe_w = max(6, int(H * 0.04))

        self.bird_r = max(8, int(H * 0.04))
        self.hit_r = self.bird_r * 0.88          # slightly forgiving hitbox
        self.bird_x = W * 0.28

        self.gravity = 3.2 * H                   # px / s^2
        self.flap_v = -0.95 * H                  # px / s (upwards)
        self.max_fall = 1.4 * H                  # px / s

        self.pipe_w = max(20, int(H * 0.15))
        self.pipe_gap = int(H * 0.34)
        self.pipe_speed = 0.46 * H               # px / s
        self.pipe_spacing = int(H * 0.75)
        self.cap_h = max(8, int(H * 0.05))
        self.cap_extra = max(2, int(H * 0.01))
        self.pipe_margin = int(H * 0.10)         # min pipe length on screen

        self.quit_size = max(56, int(H * 0.15))
        pad = int(H * 0.025)
        self.quit_rect = pygame.Rect(
            W - self.quit_size - pad, pad, self.quit_size, self.quit_size
        )

        self.font_title = pygame.font.Font(None, int(H * 0.17))
        self.font_score = pygame.font.Font(None, int(H * 0.20))
        self.font_mid = pygame.font.Font(None, int(H * 0.10))
        self.font_small = pygame.font.Font(None, int(H * 0.065))

    def _build_assets(self):
        W, H = self.W, self.H

        # Static background (sky, clouds, hills) rendered once.
        bg = pygame.Surface((W, H))
        bg.fill(SKY)
        rng = random.Random(7)
        for _ in range(max(4, W // 220)):
            cx = rng.randint(0, W)
            cy = rng.randint(int(H * 0.08), int(H * 0.40))
            s = rng.uniform(0.04, 0.07) * H
            pygame.draw.circle(bg, CLOUD, (int(cx), int(cy)), int(s))
            pygame.draw.circle(bg, CLOUD, (int(cx + s * 0.9), int(cy + s * 0.2)), int(s * 0.8))
            pygame.draw.circle(bg, CLOUD, (int(cx - s * 0.9), int(cy + s * 0.25)), int(s * 0.7))
        x = -int(H * 0.1)
        while x < W + int(H * 0.2):
            rad = int(rng.uniform(0.10, 0.20) * H)
            col = HILL if rng.random() < 0.5 else HILL_DARK
            pygame.draw.circle(bg, col, (x, self.ground_y), rad)
            x += int(rng.uniform(0.12, 0.25) * H)
        self.bg = bg.convert()

        # Bird sprites (3 wing positions), drawn once.
        self.bird_frames = [self._make_bird(dy) for dy in (-0.35, 0.0, 0.3)]

        # Full-screen white flash overlay.
        self.flash_surf = pygame.Surface((W, H))
        self.flash_surf.fill(WHITE)
        self.flash = 0.0

    def _make_bird(self, wing_dy):
        r = self.bird_r
        size = r * 4
        c = size // 2
        surf = pygame.Surface((size, size), pygame.SRCALPHA)
        ow = max(2, r // 7)

        def I(v):
            return int(round(v))

        # body
        pygame.draw.circle(surf, OUTLINE, (c, c), r)
        pygame.draw.circle(surf, BIRD, (c, c), r - ow)
        # beak
        beak = [
            (c + I(0.60 * r), c - I(0.05 * r)),
            (c + I(1.45 * r), c + I(0.15 * r)),
            (c + I(0.60 * r), c + I(0.50 * r)),
        ]
        pygame.draw.polygon(surf, BEAK, beak)
        pygame.draw.polygon(surf, OUTLINE, beak, max(1, ow // 2))
        # wing
        wing = pygame.Rect(c - I(0.90 * r), c + I(0.05 * r + wing_dy * r),
                           I(0.95 * r), I(0.60 * r))
        pygame.draw.ellipse(surf, WING, wing)
        pygame.draw.ellipse(surf, OUTLINE, wing, max(1, ow // 2))
        # eye
        pygame.draw.circle(surf, WHITE, (c + I(0.35 * r), c - I(0.30 * r)), I(0.38 * r))
        pygame.draw.circle(surf, OUTLINE, (c + I(0.35 * r), c - I(0.30 * r)), I(0.38 * r), max(1, ow // 2))
        pygame.draw.circle(surf, BLACK, (c + I(0.50 * r), c - I(0.28 * r)), max(1, I(0.17 * r)))
        return surf.convert_alpha()

    # ---- state -----------------------------------------------------------
    def reset(self):
        self.state = STATE_START
        self.bird_base_y = self.ground_y * 0.45
        self.bird_y = self.bird_base_y
        self.vel = 0.0
        self.pipes = []                 # each: [x, gap_center_y, scored]
        self.score = 0
        self.new_best = False
        self.over_time = 0.0
        self.flash = 0.0
        self.ground_scroll = 0.0
        self.anim_t = 0.0

    def _now(self):
        return pygame.time.get_ticks() / 1000.0

    def _spawn_pipe(self):
        lo = self.pipe_margin + self.pipe_gap / 2
        hi = self.ground_y - self.pipe_margin - self.pipe_gap / 2
        self.pipes.append([float(self.W), random.uniform(lo, hi), False])

    def _commit_score(self):
        if self.score > self.high:
            self.high = self.score
            self.new_best = True
            save_high_score(self.score_path, self.high)

    def _die(self):
        self.state = STATE_OVER
        self.over_time = self._now()
        self.flash = FLASH_TIME
        self._commit_score()

    # ---- input -----------------------------------------------------------
    def action(self):
        """Flap / start / restart."""
        if self.state == STATE_START:
            self.state = STATE_PLAYING
            self.vel = self.flap_v
        elif self.state == STATE_PLAYING:
            self.vel = self.flap_v
        elif self._now() - self.over_time >= RESTART_DELAY:
            self.reset()

    def tap(self, pos):
        now = self._now()
        if now - self.last_tap < TAP_DEBOUNCE:
            return
        self.last_tap = now
        if self.quit_rect.collidepoint(pos):
            self.running = False
        else:
            self.action()

    def handle_events(self):
        for e in pygame.event.get():
            if e.type == pygame.QUIT:
                self.running = False
            elif e.type == pygame.KEYDOWN:
                if e.key in (pygame.K_ESCAPE, pygame.K_q):
                    self.running = False
                elif e.key in (pygame.K_SPACE, pygame.K_UP, pygame.K_RETURN):
                    self.action()
            elif e.type == pygame.FINGERDOWN:
                # Finger coordinates are normalised (0..1).
                self.tap((e.x * self.W, e.y * self.H))
            elif e.type == pygame.MOUSEBUTTONDOWN:
                # Skip mouse events SDL synthesises from touches (already
                # handled via FINGERDOWN).
                if e.button == 1 and not getattr(e, "touch", False):
                    self.tap(e.pos)

    # ---- update ----------------------------------------------------------
    def update(self, dt):
        self.anim_t += dt
        if self.flash > 0:
            self.flash = max(0.0, self.flash - dt)

        if self.state == STATE_START:
            self.ground_scroll += self.pipe_speed * dt
            self.bird_y = self.bird_base_y + math.sin(self.anim_t * 4.0) * self.H * 0.015
        elif self.state == STATE_PLAYING:
            self._update_playing(dt)
        else:
            self._update_over(dt)

    def _update_playing(self, dt):
        self.ground_scroll += self.pipe_speed * dt

        # Bird physics
        self.vel = min(self.vel + self.gravity * dt, self.max_fall)
        self.bird_y += self.vel * dt
        if self.bird_y - self.bird_r < 0:           # ceiling: clamp, don't die
            self.bird_y = float(self.bird_r)
            self.vel = max(self.vel, 0.0)

        # Pipes
        dx = self.pipe_speed * dt
        for p in self.pipes:
            p[0] -= dx
        if not self.pipes or self.pipes[-1][0] <= self.W - self.pipe_spacing:
            self._spawn_pipe()

        for p in self.pipes:
            if not p[2] and p[0] + self.pipe_w < self.bird_x:
                p[2] = True
                self.score += 1
        limit = -(self.pipe_w + 2 * self.cap_extra)
        self.pipes = [p for p in self.pipes if p[0] > limit]

        # Collisions: pipes first, then ground.
        if self._hits_pipe():
            self._die()
            return
        if self.bird_y + self.bird_r >= self.ground_y:
            self.bird_y = self.ground_y - self.bird_r
            self.vel = 0.0
            self._die()

    def _pipe_rects(self, p):
        x, gy = p[0], p[1]
        top_h = gy - self.pipe_gap / 2
        bot_y = gy + self.pipe_gap / 2
        ce, ch = self.cap_extra, self.cap_h
        return (
            (x, 0, self.pipe_w, top_h),                              # top body
            (x - ce, top_h - ch, self.pipe_w + 2 * ce, ch),          # top cap
            (x, bot_y, self.pipe_w, self.ground_y - bot_y),          # bottom body
            (x - ce, bot_y, self.pipe_w + 2 * ce, ch),               # bottom cap
        )

    def _hits_pipe(self):
        for p in self.pipes:
            if p[0] > self.bird_x + self.bird_r + self.cap_extra:
                continue
            for (rx, ry, rw, rh) in self._pipe_rects(p):
                if circle_hits_rect(self.bird_x, self.bird_y, self.hit_r, rx, ry, rw, rh):
                    return True
        return False

    def _update_over(self, dt):
        floor = self.ground_y - self.bird_r
        if self.bird_y < floor:
            self.vel = min(self.vel + self.gravity * dt, self.max_fall)
            self.bird_y = min(self.bird_y + self.vel * dt, float(floor))
            if self.bird_y >= floor:
                self.vel = 0.0

    # ---- drawing ---------------------------------------------------------
    def text(self, s, font, center, color=WHITE):
        img = font.render(s, True, color)
        shadow = font.render(s, True, OUTLINE)
        maxw = int(self.W * 0.94)
        if img.get_width() > maxw:                  # guard for narrow screens
            k = maxw / img.get_width()
            size = (maxw, max(1, int(img.get_height() * k)))
            img = pygame.transform.smoothscale(img, size)
            shadow = pygame.transform.smoothscale(shadow, size)
        rect = img.get_rect(center=(int(center[0]), int(center[1])))
        off = max(2, font.get_height() // 16)
        self.screen.blit(shadow, rect.move(off, off))
        self.screen.blit(img, rect)

    def _draw_pipe(self, p):
        s = self.screen
        x = int(p[0])
        w = self.pipe_w
        gy = p[1]
        top_h = int(gy - self.pipe_gap / 2)
        bot_y = int(gy + self.pipe_gap / 2)
        ce, ch = self.cap_extra, self.cap_h
        bw = max(2, self.H // 160)

        def body(rx, ry, rw, rh):
            if rh <= 0:
                return
            pygame.draw.rect(s, PIPE, (rx, ry, rw, rh))
            pygame.draw.rect(s, PIPE_LIGHT, (rx + rw // 6, ry, max(2, rw // 7), rh))
            pygame.draw.rect(s, PIPE_DARK, (rx + rw - rw // 5, ry, rw // 5 - bw, rh))
            pygame.draw.rect(s, OUTLINE, (rx, ry, rw, rh), bw)

        def cap(rx, ry, rw, rh):
            pygame.draw.rect(s, PIPE, (rx, ry, rw, rh))
            pygame.draw.rect(s, PIPE_LIGHT, (rx + rw // 8, ry, max(2, rw // 8), rh))
            pygame.draw.rect(s, OUTLINE, (rx, ry, rw, rh), bw)

        body(x, 0, w, top_h - ch // 2)
        cap(x - ce, top_h - ch, w + 2 * ce, ch)
        body(x, bot_y + ch // 2, w, self.ground_y - (bot_y + ch // 2))
        cap(x - ce, bot_y, w + 2 * ce, ch)

    def _draw_ground(self):
        s = self.screen
        gy = self.ground_y
        pygame.draw.rect(s, DIRT, (0, gy, self.W, self.H - gy))
        pygame.draw.rect(s, GRASS, (0, gy, self.W, self.grass_h))
        period = self.stripe_w
        x = -(int(self.ground_scroll) % (period * 2))
        while x < self.W:
            pygame.draw.rect(s, GRASS_DARK, (x, gy, period, self.grass_h))
            x += period * 2
        pygame.draw.line(s, OUTLINE, (0, gy), (self.W, gy), 3)
        pygame.draw.line(s, OUTLINE, (0, gy + self.grass_h), (self.W, gy + self.grass_h), 2)

    def _draw_bird(self):
        if self.state == STATE_START:
            angle = 0.0
        elif self.state == STATE_PLAYING:
            angle = max(-80.0, min(30.0, -self.vel / self.H * 45.0))
        else:
            angle = -70.0
        if self.state == STATE_OVER:
            frame = 1
        else:
            frame = (0, 1, 2, 1)[int(self.anim_t * 12) % 4]
        img = pygame.transform.rotate(self.bird_frames[frame], angle)
        rect = img.get_rect(center=(int(self.bird_x), int(self.bird_y)))
        self.screen.blit(img, rect)

    def _draw_quit_button(self):
        s = self.screen
        r = self.quit_rect
        radius = int(r.width * 0.2)
        pygame.draw.rect(s, RED, r, border_radius=radius)
        pygame.draw.rect(s, WHITE, r, max(3, r.width // 16), border_radius=radius)
        pad = int(r.width * 0.30)
        lw = max(4, r.width // 10)
        a, b = (r.left + pad, r.top + pad), (r.right - pad, r.bottom - pad)
        c, d = (r.left + pad, r.bottom - pad), (r.right - pad, r.top + pad)
        pygame.draw.line(s, WHITE, a, b, lw)
        pygame.draw.line(s, WHITE, c, d, lw)

    def _draw_ui(self):
        W, H = self.W, self.H
        cx = W / 2
        if self.state == STATE_START:
            self.text("FLAPPY BIRD", self.font_title, (cx, H * 0.20), ORANGE)
            if int(self.anim_t * 1.6) % 2 == 0:
                self.text("TAP TO START", self.font_mid, (cx, H * 0.64))
            self.text("BEST: %d" % self.high, self.font_small, (cx, H * 0.74))
        elif self.state == STATE_PLAYING:
            self.text(str(self.score), self.font_score, (cx, H * 0.14))
        else:
            pw = min(int(W * 0.70), int(H * 1.2))
            ph = int(H * 0.52)
            panel = pygame.Rect(0, 0, pw, ph)
            panel.center = (int(cx), int(H * 0.14 + ph / 2))
            pygame.draw.rect(self.screen, PANEL, panel, border_radius=int(H * 0.03))
            pygame.draw.rect(self.screen, OUTLINE, panel, max(3, H // 120),
                             border_radius=int(H * 0.03))
            self.text("GAME OVER", self.font_mid, (cx, H * 0.22), ORANGE)
            self.text("SCORE: %d" % self.score, self.font_mid, (cx, H * 0.35))
            self.text("BEST: %d" % self.high, self.font_mid, (cx, H * 0.45))
            if self.new_best:
                self.text("NEW BEST!", self.font_small, (cx, H * 0.56), RED)
            if self._now() - self.over_time >= RESTART_DELAY:
                self.text("TAP TO RESTART", self.font_mid, (cx, H * 0.76))

    def draw(self):
        s = self.screen
        s.blit(self.bg, (0, 0))
        for p in self.pipes:
            self._draw_pipe(p)
        self._draw_ground()
        self._draw_bird()
        self._draw_ui()
        self._draw_quit_button()
        if self.flash > 0:
            self.flash_surf.set_alpha(int(200 * self.flash / FLASH_TIME))
            s.blit(self.flash_surf, (0, 0))
        pygame.display.flip()

    # ---- main loop -------------------------------------------------------
    def run(self):
        try:
            while self.running:
                dt = min(self.clock.tick(FPS) / 1000.0, 0.05)
                self.handle_events()
                self.update(dt)
                self.draw()
        finally:
            if self.state == STATE_PLAYING:     # quit mid-run: keep the score
                self._commit_score()
            pygame.quit()


def main():
    Game().run()


if __name__ == "__main__":
    main()
