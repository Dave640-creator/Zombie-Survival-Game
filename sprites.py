"""
Loads the real character artwork (player + zombie sprite sheets) and serves
the correctly-angled frame for a given facing direction.

The sheet each character came from has 8 pre-rendered frames per type, but
NOT in clean 45-degree rotation order — the mapping below records which
on-screen angle each column actually depicts (0 deg = facing right/east,
90 deg = facing down/south, matching pygame's atan2(dy, dx) convention).
"""
import os
import math
import pygame
from settings import ASSETS_DIR, SPRITE_TARGET_HEIGHT

# column index -> facing angle in degrees, for player/walker/runner/brute
# (0 deg = facing right/east, 90 deg = facing down/south — matches the
# game's atan2(dy, dx) convention). Verified frame-by-frame against the art.
DIR_ANGLES = {0: 90, 1: 135, 2: 0, 3: -135, 4: -90, 5: 180, 6: 45, 7: -45}

_cache: dict = {}
_boss_cache: dict = {}
_load_failed: set = set()


def _load_frame(kind: str, col: int) -> pygame.Surface | None:
    path = os.path.join(ASSETS_DIR, "sprites", f"{kind}_{col}.png")
    if not os.path.exists(path):
        return None
    try:
        img = pygame.image.load(path).convert_alpha()
    except Exception:
        return None
    target_h = SPRITE_TARGET_HEIGHT.get(kind, 80)
    scale = target_h / img.get_height()
    new_size = (max(1, int(img.get_width() * scale)), target_h)
    return pygame.transform.smoothscale(img, new_size)


def sprites_available(kind: str) -> bool:
    """True if real artwork exists for this type (vs. falling back to
    procedural vector drawing)."""
    if kind in _load_failed:
        return False
    if kind in _cache:
        return True
    frame = _load_frame(kind, 0)
    if frame is None:
        _load_failed.add(kind)
        return False
    return True


def get_frames(kind: str) -> list:
    """Loads (and caches) all 8 directional frames for a character type."""
    if kind not in _cache:
        frames = []
        for c in range(8):
            f = _load_frame(kind, c)
            frames.append(f)
        _cache[kind] = frames
    return _cache[kind]


def get_directional_sprite(kind: str, facing_angle_rad: float) -> pygame.Surface | None:
    """Returns the pre-rendered frame whose baked-in angle is closest to
    facing_angle_rad. No rotation applied — the art is used as-is."""
    frames = get_frames(kind)
    deg = math.degrees(facing_angle_rad)
    best_col, best_diff = 0, 999
    for col, ang in DIR_ANGLES.items():
        diff = abs((deg - ang + 180) % 360 - 180)
        if diff < best_diff:
            best_diff, best_col = diff, col
    return frames[best_col]


def get_boss_sprite(facing_angle_rad: float) -> pygame.Surface | None:
    """Boss only has one clean captured frame — rotate it in code instead
    of direction-swapping."""
    base = get_frames("boss")[0]
    if base is None:
        return None
    key = round(math.degrees(facing_angle_rad) / 3) * 3  # snap to reduce cache churn
    if key not in _boss_cache:
        # Source frame faces "up" (north, -90 deg) by default in the art.
        rot_deg = -math.degrees(facing_angle_rad) - 90
        _boss_cache[key] = pygame.transform.rotate(base, rot_deg)
        if len(_boss_cache) > 240:
            _boss_cache.clear()
    return _boss_cache[key]


def scale_surface(surface: pygame.Surface, sx: float, sy: float) -> pygame.Surface:
    """Cheap non-uniform scale (nearest-neighbor) for per-frame squash/stretch
    juice — fast enough to call every frame, even for many zombies."""
    w, h = surface.get_size()
    nw, nh = max(1, round(w * sx)), max(1, round(h * sy))
    if (nw, nh) == (w, h):
        return surface
    return pygame.transform.scale(surface, (nw, nh))


def tint_flash(surface: pygame.Surface, amount: float) -> pygame.Surface:
    """Returns a copy of surface brightened toward white by `amount` (0-1),
    used for the hit-flash effect on sprite-based characters."""
    if amount <= 0:
        return surface
    flash = surface.copy()
    a = max(0, min(255, int(255 * amount)))
    flash.fill((255, 255, 255, a), special_flags=pygame.BLEND_RGBA_ADD)
    return flash
