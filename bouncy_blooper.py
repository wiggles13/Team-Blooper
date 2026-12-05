#!/usr/bin/env python3
"""
Bouncy Blooper - a Flappy-Bird-style mini game that keeps a customer busy
while a long step runs. Built for pygame 2.x on a Raspberry Pi touchscreen.

HOW IT ENDS
-----------
There is no quit button. The game ends by itself when the step is finished:
  * a timer (``duration`` seconds, counted from the moment the game is
    launched), and/or
  * a ``should_stop`` callback that returns True once the step is done, and/or
  * SIGTERM (e.g. ``proc.terminate()``), which closes the game immediately.
When the timer/callback fires, the game freezes, shows an "ALL DONE!" message
for END_MESSAGE_SECONDS, then closes so your own program is back on screen.

HOW TO TRIGGER IT FROM YOUR OTHER PROGRAM
-----------------------------------------
Recommended - separate process (an error or crash in the game can never take
your main program down, and the display is handed back cleanly):

    import os, subprocess, sys
    game = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                        "bouncy_blooper.py")
    subprocess.run([sys.executable, game, "--duration", "300"])
    # <- the game has finished; carry on with your own touchscreen UI here

Or in-process (blocks until the game ends):

    import bouncy_blooper
    bouncy_blooper.run(duration=300)
    bouncy_blooper.run(duration=None, should_stop=lambda: step_done.is_set())

If your main program is itself a pygame program and you use the in-process
call, the game replaces its display window; call pygame.display.set_mode()
again afterwards to restore your own screen. (The subprocess route avoids
this.)

GAME
----
Tap the touchscreen (or click the mouse) anywhere to flap. The high score is
kept in bouncy_blooper_highscore.txt next to this script (or in
~/.bouncy_blooper_highscore.txt if that folder is read-only).

CUSTOM ART (optional)
---------------------
Put hand-made images in the "bouncy_blooper_assets" folder next to this
script (.png .jpg .jpeg .bmp .webp; the extension doesn't matter):
    bird.png               single bird sprite, facing RIGHT
    bird_1.png, bird_2.png ... wing-flap animation frames (numbered from 1,
                           no gaps; used instead of bird.png if present)
    pipe_body.png          pipe shaft, stretched to the pipe width
    pipe_cap.png           pipe opening (needs pipe_body.png); right-way-up on
                           the bottom pipe, flipped on the top pipe
    background.png         scaled/cropped to fill the screen
    ground.png             tiled and scrolled along the bottom
Any file you leave out falls back to the built-in drawn shape.

Developer extras: ESC or Q closes the game; ``--windowed`` runs in a window.
"""

import argparse
import math
import os
import random
import signal
import sys
import time

import pygame

# --------------------------------------------------------------------------
# Settings
# --------------------------------------------------------------------------
TITLE = "BOUNCY BLOOPER"

# >>> SET THIS to roughly how long the long step takes (seconds). It is used
# >>> when no --duration / duration= is given.
DEFAULT_DURATION_SECONDS = 300

END_MESSAGE_SECONDS = 5         # how long "ALL DONE!" stays up before exit
END_TITLE = "TEA DISPENSED!"
END_LINE = "Returning to the order screen..."

ASSET_DIR_NAME = "bouncy_blooper_assets"
HIGH_SCORE_NAME = "bouncy_blooper_highscore.txt"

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
# File helpers
# --------------------------------------------------------------------------
def _script_dir():
    try:
        return os.path.dirname(os.path.abspath(__file__))
    except NameError:
        return os.getcwd()


def score_file_path():
    base = _script_dir()
    if os.access(base, os.W_OK):
        return os.path.join(base, HIGH_SCORE_NAME)
    return os.path.join(os.path.expanduser("~"), "." + HIGH_SCORE_NAME)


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
# Custom asset helpers
# --------------------------------------------------------------------------
ASSET_EXTS = (".png", ".jpg", ".jpeg", ".bmp", ".webp")
ASSET_DIR = os.path.join(_script_dir(), ASSET_DIR_NAME)
LOADED_ASSETS = []


def load_image(name):
    """Load <asset dir>/<name>.<ext> as a per-pixel-alpha Surface, or None."""
    for ext in ASSET_EXTS:
        path = os.path.join(ASSET_DIR, name + ext)
        if os.path.isfile(path):
            try:
                img = pygame.image.load(path).convert_alpha()
            except (pygame.error, OSError) as exc:
                print("Could not load %s: %s" % (path, exc), file=sys.stderr)
                return None
            LOADED_ASSETS.append(name + ext)
            return img
    return None


def scale_to_height(img, h):
    h = max(1, int(h))
    w = max(1, int(round(img.get_width() * h / float(img.get_height()))))
    return pygame.transform.smoothscale(img, (w, h))


def cover_surface(img, W, H):
    """Scale img to fill W x H (keeping aspect ratio), centre-crop."""
    k = max(W / float(img.get_width()), H / float(img.get_height()))
    sw = max(W, int(math.ceil(img.get_width() * k)))
    sh = max(H, int(math.ceil(img.get_height() * k)))
    scaled = pygame.transform.smoothscale(img, (sw, sh))
    out = pygame.Surface((W, H))
    out.fill(SKY)
    out.blit(scaled, ((W - sw) // 2, (H - sh) // 2))
    return out.convert()


def pingpong(n):
    """Frame order for a flap cycle: 3 frames -> 0,1,2,1."""
    return list(range(n)) + list(range(n - 2, 0, -1))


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
    def __init__(self, duration=DEFAULT_DURATION_SECONDS, should_stop=None,
                 fullscreen=True):
        if duration is None and should_stop is None:
            raise ValueError("Give a duration, a should_stop callback, or both.")
        if duration is not None and duration <= 0:
            raise ValueError("duration must be greater than 0 seconds.")

        # The timer counts from launch, i.e. from when the long step began.
        self.deadline = None if duration is None else time.monotonic() + duration
        self.should_stop = should_stop

        self.running = True
        self.finishing = False
        self.finish_time = 0.0
        self.last_tap = -1.0
        self.state = STATE_START
        self.score = 0
        self.high = 0
        self._closed = False
        self.prev_cursor = None
        self.owns_pygame = not pygame.get_init()

        try:
            pygame.init()
            pygame.display.set_caption("Bouncy Blooper")
            self.screen = self._open_display(fullscreen)
            self.W, self.H = self.screen.get_size()
            if HIDE_CURSOR:
                self.prev_cursor = pygame.mouse.set_visible(False)

            self.clock = pygame.time.Clock()
            self._setup_scaling()
            self._build_assets()

            self.score_path = score_file_path()
            self.high = load_high_score(self.score_path)
            self.reset()
        except BaseException:
            self._cleanup()
            raise

    @staticmethod
    def _open_display(fullscreen):
        if fullscreen:
            try:
                return pygame.display.set_mode((0, 0), pygame.FULLSCREEN)
            except pygame.error:
                pass
        return pygame.display.set_mode((800, 480))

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

        self.font_title = pygame.font.Font(None, int(H * 0.17))
        self.font_score = pygame.font.Font(None, int(H * 0.20))
        self.font_mid = pygame.font.Font(None, int(H * 0.10))
        self.font_small = pygame.font.Font(None, int(H * 0.065))

    def _build_assets(self):
        W, H = self.W, self.H
        del LOADED_ASSETS[:]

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
        custom_bg = load_image("background")
        if custom_bg is not None:
            self.bg = cover_surface(custom_bg, W, H)

        # Bird sprites: custom images if provided, else drawn once.
        self.bird_frames = self._load_bird_frames()
        if not self.bird_frames:
            self.bird_frames = [self._make_bird(dy) for dy in (-0.35, 0.0, 0.3)]
        self.bird_seq = pingpong(len(self.bird_frames))
        self.bird_rest_frame = len(self.bird_frames) // 2

        # Full-screen overlays.
        self.flash_surf = pygame.Surface((W, H))
        self.flash_surf.fill(WHITE)
        self.dim_surf = pygame.Surface((W, H))
        self.dim_surf.fill(BLACK)
        self.dim_surf.set_alpha(150)
        self.flash = 0.0

        self._load_custom_art()
        if LOADED_ASSETS:
            print("Bouncy Blooper custom assets loaded:", ", ".join(LOADED_ASSETS))

    def _load_custom_art(self):
        W = self.W
        # Pipes
        self.pipe_body = None
        self.pipe_cap_bottom = None
        self.pipe_cap_top = None
        body = load_image("pipe_body")
        if body is not None:
            self.pipe_body = pygame.transform.smoothscale(
                body, (self.pipe_w, self.ground_y))
            cap = load_image("pipe_cap")
            if cap is not None:
                cw = self.pipe_w + 2 * self.cap_extra
                self.pipe_cap_bottom = pygame.transform.smoothscale(
                    cap, (cw, self.cap_h))
                self.pipe_cap_top = pygame.transform.flip(
                    self.pipe_cap_bottom, False, True)
            else:
                self.cap_extra = 0      # no cap art: hitbox = plain shaft
        # Ground
        self.ground_strip = None
        self.ground_tile_w = 1
        g = load_image("ground")
        if g is not None:
            tile = scale_to_height(g, self.ground_h)
            tw = tile.get_width()
            strip = pygame.Surface((W + tw, self.ground_h), pygame.SRCALPHA)
            x = 0
            while x < W + tw:
                strip.blit(tile, (x, 0))
                x += tw
            self.ground_strip = strip.convert_alpha()
            self.ground_tile_w = tw

    def _load_bird_frames(self):
        raw = []
        while True:
            img = load_image("bird_%d" % (len(raw) + 1))
            if img is None:
                break
            raw.append(img)
        if not raw:
            single = load_image("bird")
            if single is not None:
                raw.append(single)
        return [scale_to_height(f, self.bird_r * 2) for f in raw]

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

    def stop(self):
        """Close the game immediately (used by the SIGTERM handler)."""
        self.running = False

    # ---- finishing (timer / callback) -------------------------------------
    def _check_finish(self):
        if self.finishing:
            if time.monotonic() - self.finish_time >= END_MESSAGE_SECONDS:
                self.running = False
            return
        done = self.deadline is not None and time.monotonic() >= self.deadline
        if not done and self.should_stop is not None:
            done = bool(self.should_stop())
        if done:
            self.finishing = True
            self.finish_time = time.monotonic()
            self._commit_score()                 # keep a new best mid-run
            if END_MESSAGE_SECONDS <= 0:
                self.running = False

    # ---- input -----------------------------------------------------------
    def action(self):
        """Flap / start / restart."""
        if self.finishing:
            return
        if self.state == STATE_START:
            self.state = STATE_PLAYING
            self.vel = self.flap_v
        elif self.state == STATE_PLAYING:
            self.vel = self.flap_v
        elif self._now() - self.over_time >= RESTART_DELAY:
            self.reset()

    def tap(self):
        now = self._now()
        if now - self.last_tap < TAP_DEBOUNCE:
            return
        self.last_tap = now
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
                self.tap()
            elif e.type == pygame.MOUSEBUTTONDOWN:
                # Skip mouse events SDL synthesises from touches (already
                # handled via FINGERDOWN).
                if e.button == 1 and not getattr(e, "touch", False):
                    self.tap()

    # ---- update ----------------------------------------------------------
    def update(self, dt):
        self.anim_t += dt
        if self.flash > 0:
            self.flash = max(0.0, self.flash - dt)
        if self.finishing:                       # freeze the game
            return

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

        if self.pipe_body is not None:              # custom pipe art
            if top_h > 0:
                s.blit(self.pipe_body, (x, 0), (0, self.ground_y - top_h, w, top_h))
            bh = self.ground_y - bot_y
            if bh > 0:
                s.blit(self.pipe_body, (x, bot_y), (0, 0, w, bh))
            if self.pipe_cap_bottom is not None:
                s.blit(self.pipe_cap_top, (x - ce, top_h - ch))
                s.blit(self.pipe_cap_bottom, (x - ce, bot_y))
            return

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
        if self.ground_strip is not None:           # custom ground art
            x = -(int(self.ground_scroll) % self.ground_tile_w)
            s.blit(self.ground_strip, (x, gy))
            return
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
            frame = self.bird_rest_frame
        else:
            frame = self.bird_seq[int(self.anim_t * 12) % len(self.bird_seq)]
        img = pygame.transform.rotate(self.bird_frames[frame], angle)
        rect = img.get_rect(center=(int(self.bird_x), int(self.bird_y)))
        self.screen.blit(img, rect)

    def _draw_ui(self):
        W, H = self.W, self.H
        cx = W / 2
        if self.state == STATE_START:
            self.text(TITLE, self.font_title, (cx, H * 0.20), ORANGE)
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

    def _draw_end(self):
        cx = self.W / 2
        self.screen.blit(self.dim_surf, (0, 0))
        self.text(END_TITLE, self.font_title, (cx, self.H * 0.40), ORANGE)
        self.text(END_LINE, self.font_small, (cx, self.H * 0.57))

    def draw(self):
        s = self.screen
        s.blit(self.bg, (0, 0))
        for p in self.pipes:
            self._draw_pipe(p)
        self._draw_ground()
        self._draw_bird()
        if self.finishing:
            self._draw_end()
        else:
            self._draw_ui()
        if self.flash > 0:
            self.flash_surf.set_alpha(int(200 * self.flash / FLASH_TIME))
            s.blit(self.flash_surf, (0, 0))
        pygame.display.flip()

    # ---- main loop / shutdown -------------------------------------------
    def run(self):
        try:
            while self.running:
                dt = min(self.clock.tick(FPS) / 1000.0, 0.05)
                self.handle_events()
                self._check_finish()
                self.update(dt)
                self.draw()
        finally:
            if self.state == STATE_PLAYING:     # closed mid-run: keep the score
                self._commit_score()
            self._cleanup()

    def _cleanup(self):
        """Hand the display and input back. Safe to call more than once."""
        if self._closed:
            return
        self._closed = True
        try:
            pygame.event.clear()                # no stray taps for whoever is next
        except pygame.error:
            pass
        if self.owns_pygame:
            pygame.quit()
        elif self.prev_cursor is not None:      # pygame belongs to the caller
            try:
                pygame.mouse.set_visible(bool(self.prev_cursor))
            except pygame.error:
                pass


# --------------------------------------------------------------------------
# Entry points
# --------------------------------------------------------------------------
def run(duration=DEFAULT_DURATION_SECONDS, should_stop=None, fullscreen=True):
    """Play until `duration` seconds have passed (counted from this call) or
    `should_stop()` returns True, show the "ALL DONE!" message, then return.
    Pass duration=None to rely on should_stop alone."""
    Game(duration, should_stop, fullscreen).run()


def main(argv=None):
    parser = argparse.ArgumentParser(description="Bouncy Blooper mini game")
    parser.add_argument(
        "--duration", type=float, default=DEFAULT_DURATION_SECONDS,
        metavar="SECONDS",
        help="how long to run before closing (default: %(default)s)")
    parser.add_argument(
        "--windowed", action="store_true",
        help="run in an 800x480 window instead of fullscreen (for development)")
    args = parser.parse_args(argv)
    if not args.duration > 0:
        parser.error("--duration must be greater than 0")

    game = Game(args.duration, None, fullscreen=not args.windowed)

    def _on_signal(signum, frame):
        game.stop()

    signal.signal(signal.SIGTERM, _on_signal)
    signal.signal(signal.SIGINT, _on_signal)
    game.run()
    return 0


if __name__ == "__main__":
    sys.exit(main())
