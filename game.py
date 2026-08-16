# game.py — Wave system, map, camera, minimap

import pygame
import math
import random
import os
from settings import *
from zombie import Zombie, PowerUp  # noqa: F401 (ZOMBIE_CRAWLER pulled in via settings *)
from bullet import ParticleSystem
import sprites as _sprites

# ─── Real prop artwork (assets/props) ──────────────────────────────────────────
_WALL_TEXTURE: pygame.Surface | None = None
_PROP_IMAGES:  dict = {}
_PROPS_LOADED  = False
PROP_NAMES = ["crate_green", "crate_gray", "crate_red", "crate_teal",
              "sandbag", "pallet", "tire_stack2", "bench"]


def _load_props() -> None:
    global _WALL_TEXTURE, _PROPS_LOADED
    if _PROPS_LOADED:
        return
    _PROPS_LOADED = True
    props_dir = os.path.join(ASSETS_DIR, "props")
    wall_path = os.path.join(props_dir, "wall_texture.png")
    if os.path.exists(wall_path):
        try:
            _WALL_TEXTURE = pygame.image.load(wall_path).convert()
        except Exception:
            _WALL_TEXTURE = None
    for name in PROP_NAMES:
        path = os.path.join(props_dir, f"{name}.png")
        if os.path.exists(path):
            try:
                _PROP_IMAGES[name] = pygame.image.load(path).convert_alpha()
            except Exception:
                pass


def props_available() -> bool:
    _load_props()
    return _WALL_TEXTURE is not None


# Fixed-seed decorative clutter (crates/barrels/etc.) scattered across the
# map — purely visual, does not affect collision.
_DECORATIONS: list | None = None


def get_decorations(obstacle_rects: list) -> list:
    """Returns [(name, x, y, scale, flip), ...] scattered across open floor,
    avoiding obstacles. Computed once and cached."""
    global _DECORATIONS
    if _DECORATIONS is not None:
        return _DECORATIONS
    _load_props()
    _DECORATIONS = []
    if not _PROP_IMAGES:
        return _DECORATIONS
    rng = random.Random(12345)
    names = list(_PROP_IMAGES.keys())
    attempts = 0
    placed = 0
    target = 26
    while placed < target and attempts < 400:
        attempts += 1
        x = rng.randint(TILE_SIZE * 2, MAP_WIDTH - TILE_SIZE * 2)
        y = rng.randint(TILE_SIZE * 2, MAP_HEIGHT - TILE_SIZE * 2)
        test_rect = pygame.Rect(x - 30, y - 30, 60, 60)
        if any(test_rect.colliderect(r) for r in obstacle_rects):
            continue
        too_close = any(math.hypot(x - dx, y - dy) < 90 for (_, dx, dy, _, _) in _DECORATIONS)
        if too_close:
            continue
        name = rng.choice(names)
        scale = rng.uniform(0.85, 1.25)
        flip = rng.random() < 0.5
        _DECORATIONS.append((name, x, y, scale, flip))
        placed += 1
    return _DECORATIONS


def draw_decorations(surface: pygame.Surface, obstacle_rects: list,
                     cam_x: float, cam_y: float) -> None:
    if not props_available():
        return
    for name, x, y, scale, flip in get_decorations(obstacle_rects):
        img = _PROP_IMAGES.get(name)
        if img is None:
            continue
        sx, sy = x - int(cam_x), y - int(cam_y)
        if sx < -80 or sy < -80 or sx > SCREEN_WIDTH + 80 or sy > SCREEN_HEIGHT + 80:
            continue
        w, h = img.get_size()
        target_h = max(18, int(h * scale * 0.6))
        target_w = max(18, int(w * target_h / h))
        scaled = pygame.transform.smoothscale(img, (target_w, target_h))
        if flip:
            scaled = pygame.transform.flip(scaled, True, False)
        shadow_w, shadow_h = int(target_w * 0.8), max(6, int(target_h * 0.28))
        shadow = pygame.Surface((shadow_w, shadow_h), pygame.SRCALPHA)
        pygame.draw.ellipse(shadow, (0, 0, 0, 110), shadow.get_rect())
        surface.blit(shadow, (sx - shadow_w // 2, sy + target_h // 2 - shadow_h // 2))
        surface.blit(scaled, (sx - target_w // 2, sy - target_h // 2))

# ─── Pre-baked surfaces ───────────────────────────────────────────────────────
_VIGNETTE_SURFACE: pygame.Surface | None = None
_FLOOR_SURF:       pygame.Surface | None = None

def get_vignette() -> pygame.Surface:
    global _VIGNETTE_SURFACE
    if _VIGNETTE_SURFACE is None:
        w, h = SCREEN_WIDTH, SCREEN_HEIGHT
        _VIGNETTE_SURFACE = pygame.Surface((w, h), pygame.SRCALPHA)
        steps = 55
        for i in range(steps):
            alpha = int(160 * (1 - i / steps) ** 2.2)
            thick = max(1, (steps - i) * 2)
            inset = i * (min(w, h) // 2) // steps
            pygame.draw.rect(_VIGNETTE_SURFACE, (0, 0, 0, alpha),
                             (inset, inset, w - 2 * inset, h - 2 * inset), thick)
    return _VIGNETTE_SURFACE

def get_floor_surface() -> pygame.Surface:
    global _FLOOR_SURF
    if _FLOOR_SURF is None:
        _FLOOR_SURF = _build_tile_surface()
    return _FLOOR_SURF

def _build_tile_surface() -> pygame.Surface:
    surf = pygame.Surface((MAP_WIDTH, MAP_HEIGHT))
    surf.fill((14, 18, 14))
    for col in range(MAP_COLS):
        for row in range(MAP_ROWS):
            sx = col * TILE_SIZE
            sy = row * TILE_SIZE
            shade = 22 if (col + row) % 2 == 0 else 17
            pygame.draw.rect(surf, (shade, shade + 2, shade),
                             (sx + 1, sy + 1, TILE_SIZE - 2, TILE_SIZE - 2))
            rng = random.Random(col * 997 + row * 1009)
            if rng.random() < 0.4:
                cx2   = sx + rng.randint(8, TILE_SIZE - 8)
                cy2   = sy + rng.randint(8, TILE_SIZE - 8)
                angle = rng.uniform(0, math.tau)
                length = rng.randint(6, 22)
                ex = cx2 + int(math.cos(angle) * length)
                ey = cy2 + int(math.sin(angle) * length)
                pygame.draw.line(surf, (8, 8, 8), (cx2, cy2), (ex, ey), 1)
                if rng.random() < 0.4:
                    mid = (cx2 + ex) // 2, (cy2 + ey) // 2
                    ba  = angle + rng.uniform(0.4, 1.2) * rng.choice([-1, 1])
                    bl  = rng.randint(4, 12)
                    pygame.draw.line(surf, (8, 8, 8), mid,
                                     (mid[0] + int(math.cos(ba) * bl),
                                      mid[1] + int(math.sin(ba) * bl)), 1)
            if rng.random() < 0.12:
                pygame.draw.circle(surf, (10, 12, 10),
                                   (sx + rng.randint(10, TILE_SIZE - 10),
                                    sy + rng.randint(10, TILE_SIZE - 10)),
                                   rng.randint(4, 12))
    return surf


def build_obstacle_rects() -> list[pygame.Rect]:
    rects = []
    for (col, row, w, h) in OBSTACLES:
        rects.append(pygame.Rect(col * TILE_SIZE, row * TILE_SIZE,
                                 w * TILE_SIZE, h * TILE_SIZE))
    return rects


def _draw_tile_bg(surface: pygame.Surface, cam_x: float, cam_y: float) -> None:
    floor = get_floor_surface()
    surface.blit(floor, (0, 0),
                 (int(cam_x), int(cam_y), SCREEN_WIDTH, SCREEN_HEIGHT))


def _draw_obstacles(surface: pygame.Surface, rects: list[pygame.Rect],
                    cam_x: float, cam_y: float) -> None:
    use_texture = props_available()
    for rect in rects:
        sx = rect.x - int(cam_x)
        sy = rect.y - int(cam_y)
        if sx > SCREEN_WIDTH or sy > SCREEN_HEIGHT or \
           sx + rect.width < 0 or sy + rect.height < 0:
            continue
        w, h = rect.width, rect.height
        pygame.draw.rect(surface, (0, 0, 0), (sx + 7, sy + 7, w, h))

        if use_texture:
            _draw_wall_textured(surface, sx, sy, w, h)
        else:
            _draw_wall_procedural(surface, sx, sy, w, h)


def _draw_wall_textured(surface: pygame.Surface, sx: int, sy: int, w: int, h: int) -> None:
    tex = _WALL_TEXTURE
    tw, th = tex.get_size()
    tile_surf = pygame.Surface((w, h))
    for ty in range(0, h, th):
        for tx in range(0, w, tw):
            tile_surf.blit(tex, (tx, ty))
    surface.blit(tile_surf, (sx, sy))
    pygame.draw.rect(surface, (10, 10, 10), (sx, sy, w, h), 1)
    pygame.draw.rect(surface, (150, 150, 150), (sx, sy, w, 2))  # top highlight edge


def _draw_wall_procedural(surface: pygame.Surface, sx: int, sy: int, w: int, h: int) -> None:
    pygame.draw.rect(surface, (58, 58, 60), (sx, sy, w, h))
    brick_h = 16
    for row in range(h // brick_h + 1):
        by     = sy + row * brick_h
        offset = 18 if row % 2 else 0
        for col in range(w // 36 + 2):
            bx = sx + col * 36 - offset
            clipped_bx = max(bx, sx)
            clipped_w  = min(bx + 34, sx + w) - clipped_bx
            if clipped_w > 0:
                pygame.draw.rect(surface, (48, 48, 50),
                                 (clipped_bx, by, clipped_w, brick_h - 2))
                pygame.draw.rect(surface, (38, 38, 40),
                                 (clipped_bx, by, clipped_w, brick_h - 2), 1)
    pygame.draw.rect(surface, (95, 95, 98), (sx, sy, w, 3))
    pygame.draw.rect(surface, (105, 105, 108), (sx, sy, w, h), 2)


# ─── Camera ───────────────────────────────────────────────────────────────────
class Camera:
    def __init__(self):
        self.x = 0.0; self.y = 0.0
        self.shake_timer      = 0.0
        self._shake_intensity = SHAKE_INTENSITY
        self.shake_x = 0.0; self.shake_y = 0.0

    def update(self, target_x: float, target_y: float, dt: float) -> None:
        self.x += (target_x - SCREEN_WIDTH  // 2 - self.x) * 9 * dt
        self.y += (target_y - SCREEN_HEIGHT // 2 - self.y) * 9 * dt
        self.x  = max(0, min(MAP_WIDTH  - SCREEN_WIDTH,  self.x))
        self.y  = max(0, min(MAP_HEIGHT - SCREEN_HEIGHT, self.y))
        if self.shake_timer > 0:
            self.shake_timer -= dt
            si = int(self._shake_intensity)
            self.shake_x = random.randint(-si, si)
            self.shake_y = random.randint(-si, si)
        else:
            self.shake_x = self.shake_y = 0

    @property
    def cx(self) -> float: return self.x + self.shake_x
    @property
    def cy(self) -> float: return self.y + self.shake_y

    def shake(self, intensity: int = SHAKE_INTENSITY,
              duration: float = SHAKE_DURATION) -> None:
        self._shake_intensity = intensity
        self.shake_timer = max(self.shake_timer, duration)


# ─── Wave Manager ─────────────────────────────────────────────────────────────
class WaveManager:
    def __init__(self):
        self.wave   = 0
        self.timer  = 0.0
        self.spawn_queue:  list[dict] = []
        self.spawn_timer   = 0.0
        self.spawned_count = 0
        self.in_break      = False
        self.break_timer   = 0.0
        self._wave_start_time = 0.0   # for wave-clear speed bonus
        self._start_next_wave()

    def _start_next_wave(self) -> None:
        self.wave  += 1
        self.timer  = 0.0
        count = int(WAVE_BASE_ZOMBIES * (WAVE_SCALE ** (self.wave - 1)))
        self._build_spawn_queue(count)
        self.in_break   = False
        self._wave_start_time = 0.0

    def _build_spawn_queue(self, count: int) -> None:
        is_boss = (self.wave % BOSS_WAVE_INTERVAL == 0)
        queue   = []
        if is_boss:
            queue.append({"type": ZOMBIE_BOSS, "delay": 2.5})
        for i in range(count):
            roll = random.random()
            if self.wave <= 2:
                ztype = ZOMBIE_NORMAL
            elif roll < 0.45:
                ztype = ZOMBIE_NORMAL
            elif roll < 0.70:
                ztype = ZOMBIE_FAST
            elif roll < 0.88:
                ztype = ZOMBIE_TANK
            else:
                ztype = ZOMBIE_CRAWLER
            delay = 0.6 + i * (1.3 / max(1, self.wave ** 0.4))
            queue.append({"type": ztype, "delay": delay})
        self.spawn_queue   = queue
        self.spawn_timer   = 0.0
        self.spawned_count = 0

    def update(self, dt: float, zombies: list, obstacles: list,
               elapsed: float = 0.0):
        """Returns (new_zombies, wave_just_started, in_break, break_ratio, wave_clear_bonus)."""
        self.timer += dt

        if self.in_break:
            self.break_timer -= dt
            if self.break_timer <= 0:
                self._start_next_wave()
                self._wave_start_time = elapsed
                return [], True, False, 0.0, 0
            return [], False, True, self.break_timer / WAVE_BREAK_DURATION, 0

        self.spawn_timer += dt
        new_zombies = []
        while self.spawn_queue and self.spawn_timer >= self.spawn_queue[0]["delay"]:
            entry = self.spawn_queue.pop(0)
            z = self._spawn_zombie(entry["type"], obstacles)
            new_zombies.append(z)
            self.spawned_count += 1

        # All spawned + all dead → wave clear
        live = [z for z in zombies if not z.dying and not z.spawning]
        if not self.spawn_queue and zombies and not live:
            self.in_break    = True
            self.break_timer = WAVE_BREAK_DURATION
            # Speed bonus: faster clear = bigger bonus
            time_taken = elapsed - self._wave_start_time
            speed_bonus = max(0, int(WAVE_CLEAR_BONUS * (1.0 - time_taken / 60.0)))
            return new_zombies, False, True, 1.0, speed_bonus

        return new_zombies, False, False, 0.0, 0

    def _spawn_zombie(self, ztype: dict, obstacles: list) -> Zombie:
        for _ in range(60):
            edge   = random.randint(0, 3)
            margin = TILE_SIZE * 2
            if edge == 0:
                x = random.uniform(margin, MAP_WIDTH - margin); y = margin
            elif edge == 1:
                x = random.uniform(margin, MAP_WIDTH - margin); y = MAP_HEIGHT - margin
            elif edge == 2:
                x = margin; y = random.uniform(margin, MAP_HEIGHT - margin)
            else:
                x = MAP_WIDTH - margin; y = random.uniform(margin, MAP_HEIGHT - margin)
            r    = ztype["radius"]
            test = pygame.Rect(x - r, y - r, r * 2, r * 2)
            if not any(obs.colliderect(test) for obs in obstacles):
                return Zombie(x, y, ztype, self.wave)
        return Zombie(MAP_WIDTH // 2 + random.randint(-300, 300),
                      MAP_HEIGHT // 2 + random.randint(-300, 300),
                      ztype, self.wave)


# ─── Minimap ──────────────────────────────────────────────────────────────────
_MINIMAP_BG: pygame.Surface | None = None

def _build_minimap_bg(obstacles: list) -> pygame.Surface:
    surf = pygame.Surface((MINIMAP_W, MINIMAP_H), pygame.SRCALPHA)
    surf.fill((10, 14, 10, MINIMAP_ALPHA))
    scale_x = MINIMAP_W / MAP_WIDTH
    scale_y = MINIMAP_H / MAP_HEIGHT
    for obs in obstacles:
        mx = int(obs.x      * scale_x)
        my = int(obs.y      * scale_y)
        mw = max(2, int(obs.width  * scale_x))
        mh = max(2, int(obs.height * scale_y))
        pygame.draw.rect(surf, (80, 80, 85, 220), (mx, my, mw, mh))
    pygame.draw.rect(surf, (80, 80, 80, 180), (0, 0, MINIMAP_W, MINIMAP_H), 1)
    return surf

def draw_minimap(surface: pygame.Surface, player, zombies: list,
                 obstacles: list, powerups: list) -> None:
    global _MINIMAP_BG
    if _MINIMAP_BG is None:
        _MINIMAP_BG = _build_minimap_bg(obstacles)

    pad = 10
    frame = pygame.Rect(SCREEN_WIDTH - MINIMAP_MARGIN - MINIMAP_W - pad * 2 - 2,
                        SCREEN_HEIGHT - MINIMAP_MARGIN - MINIMAP_H - pad * 2 - 22 - 2,
                        MINIMAP_W + pad * 2 + 4, MINIMAP_H + pad * 2 + 22 + 4)
    frame_surf = pygame.Surface((frame.width, frame.height), pygame.SRCALPHA)
    pygame.draw.rect(frame_surf, (*PANEL_BG, PANEL_BG_ALPHA), frame_surf.get_rect(),
                     border_radius=PANEL_RADIUS)
    pygame.draw.rect(frame_surf, PANEL_BORDER, frame_surf.get_rect(), 2, border_radius=PANEL_RADIUS)
    surface.blit(frame_surf, frame.topleft)

    from bullet import get_font
    title = get_font("consolas", 12, bold=True).render("MINIMAP", True, LIGHT_GRAY)
    surface.blit(title, (frame.x + 10, frame.y + 8))
    draw_skull_icon_local(surface, frame.right - 16, frame.y + 15, 7)

    mx = frame.x + pad + 2
    my = frame.y + 22 + pad

    # Blit pre-baked background
    surface.blit(_MINIMAP_BG, (mx, my))

    scale_x = MINIMAP_W / MAP_WIDTH
    scale_y = MINIMAP_H / MAP_HEIGHT

    # Power-ups
    for pu in powerups:
        px = mx + int(pu.x * scale_x)
        py = my + int(pu.y * scale_y)
        color = tuple(min(255, c) for c in pu.data["color"])
        pygame.draw.circle(surface, color, (px, py), 2)

    # Zombies
    for z in zombies:
        if z.dying or z.spawning:
            continue
        zx = mx + int(z.x * scale_x)
        zy = my + int(z.y * scale_y)
        dot_color = z.base_color
        pygame.draw.circle(surface, dot_color, (zx, zy), 2)

    # Player — bright white dot with pulse
    px2 = mx + int(player.x * scale_x)
    py2 = my + int(player.y * scale_y)
    t   = pygame.time.get_ticks() * 0.004
    pulse_r = int(4 + math.sin(t) * 1.5)
    pygame.draw.circle(surface, (60, 160, 255), (px2, py2), pulse_r)
    pygame.draw.circle(surface, WHITE,           (px2, py2), 2)


def draw_skull_icon_local(surface, cx, cy, r, color=(210, 40, 40)):
    pygame.draw.circle(surface, color, (cx, cy - r * 0.15), r)
    pygame.draw.rect(surface, color, (cx - r * 0.55, cy, r * 1.1, r * 0.6), border_radius=1)
    eye_r = max(1, int(r * 0.22))
    pygame.draw.circle(surface, PANEL_BG, (int(cx - r * 0.35), int(cy - r * 0.15)), eye_r)
    pygame.draw.circle(surface, PANEL_BG, (int(cx + r * 0.35), int(cy - r * 0.15)), eye_r)


# ─── Low-HP danger vignette ───────────────────────────────────────────────────
def draw_danger_vignette(surface: pygame.Surface, hp: int, max_hp: int) -> None:
    """Pulsing red edge when HP is low."""
    ratio = hp / max_hp
    if ratio > 0.35:
        return
    intensity = (0.35 - ratio) / 0.35    # 0..1
    pulse     = abs(math.sin(pygame.time.get_ticks() * 0.003))
    alpha     = int(120 * intensity * pulse)
    if alpha < 5:
        return
    s = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT), pygame.SRCALPHA)
    for i in range(30):
        ring_alpha = max(0, alpha - i * 3)
        inset = i * 6
        pygame.draw.rect(s, (180, 0, 0, ring_alpha),
                         (inset, inset,
                          SCREEN_WIDTH  - 2 * inset,
                          SCREEN_HEIGHT - 2 * inset), 6)
    surface.blit(s, (0, 0))


# ─── Helpers ──────────────────────────────────────────────────────────────────
def draw_vignette(surface: pygame.Surface) -> None:
    surface.blit(get_vignette(), (0, 0))

def draw_zombie_arrows(surface: pygame.Surface, zombies: list,
                       cam_x: float, cam_y: float) -> None:
    cx, cy = SCREEN_WIDTH // 2, SCREEN_HEIGHT // 2
    margin = 44
    drawn_angles = []
    for z in zombies:
        if z.dying or z.spawning:
            continue
        sx = z.x - cam_x
        sy = z.y - cam_y
        if -z.radius <= sx <= SCREEN_WIDTH + z.radius and \
           -z.radius <= sy <= SCREEN_HEIGHT + z.radius:
            continue
        dx    = sx - cx
        dy    = sy - cy
        angle = math.atan2(dy, dx)
        if any(abs(angle - a) < 0.18 for a in drawn_angles):
            continue
        drawn_angles.append(angle)
        ex = max(margin, min(SCREEN_WIDTH  - margin,
                             cx + math.cos(angle) * (cx - margin)))
        ey = max(margin, min(SCREEN_HEIGHT - margin,
                             cy + math.sin(angle) * (cy - margin)))
        tip   = (int(ex), int(ey))
        left  = (int(ex - math.cos(angle - 2.5) * 12),
                 int(ey - math.sin(angle - 2.5) * 12))
        right = (int(ex - math.cos(angle + 2.5) * 12),
                 int(ey - math.sin(angle + 2.5) * 12))
        pygame.draw.polygon(surface, z.base_color, [tip, left, right])
        pygame.draw.polygon(surface, WHITE, [tip, left, right], 1)


# ─── Score / Highscore ────────────────────────────────────────────────────────
SCORE_FILE = "highscore.dat"

def load_high_score() -> int:
    try:
        with open(SCORE_FILE, "r") as f:
            return int(f.read().strip())
    except Exception:
        return 0

def save_high_score(score: int) -> None:
    try:
        with open(SCORE_FILE, "w") as f:
            f.write(str(score))
    except Exception:
        pass
