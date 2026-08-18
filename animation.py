"""
Reusable sprite-animation system.

Directory convention (relative to settings.ASSETS_DIR/sprites):
    <character>/<state>/<direction>_<frame_index>.png

    <character>  e.g. "player", "normal", "fast", "tank", "boss"
    <state>      e.g. "idle", "walk", "run", "shoot", "reload", "grenade",
                 "hit", "attack", "death"
    <direction>  one of DIRECTIONS below
    <frame_index> 0, 1, 2, ... (however many exist — the loader just keeps
                 reading until a file is missing)

A state with zero frames on disk is simply "not available" — callers check
has_state()/get_frame() returning None and fall back themselves (to another
state, or to fully procedural drawing). Missing files never crash the game.
"""
import os
import math
import pygame

DIRECTIONS = ["down", "down_left", "left", "up_left",
              "up", "up_right", "right", "down_right"]

# facing_angle convention: 0 = east/right, 90 = south/down (atan2(dy, dx))
_DIR_DEGREES = {
    "right": 0, "down_right": 45, "down": 90, "down_left": 135,
    "left": 180, "up_left": -135, "up": -90, "up_right": -45,
}


def facing_to_direction(angle_rad: float) -> str:
    """Snaps a facing angle (radians) to the nearest of the 8 named directions."""
    deg = math.degrees(angle_rad)
    best, best_diff = "down", 999.0
    for name, ang in _DIR_DEGREES.items():
        diff = abs((deg - ang + 180) % 360 - 180)
        if diff < best_diff:
            best_diff, best = diff, name
    return best


class SpriteAnimation:
    """Tracks playback (current frame + timer) for one character instance.
    Frame surfaces themselves are cached at the class level and shared
    across every instance of the same character."""

    _frame_cache: dict = {}     # (character, state, direction) -> [Surface, ...]
    _missing_logged: set = set()

    # Default seconds-per-frame for each state; override per-call if needed.
    DEFAULT_SPEEDS = {
        "idle": 0.35, "walk": 0.10, "run": 0.07, "attack": 0.07,
        "shoot": 0.05, "reload": 0.09, "grenade": 0.08,
        "hit": 0.07, "death": 0.09,
    }
    LOOPING_STATES = {"idle", "walk", "run"}

    def __init__(self, character: str, target_height: int, assets_root: str):
        self.character     = character
        self.target_height = target_height
        self.assets_root   = os.path.join(assets_root, "sprites")
        self.state         = "idle"
        self.direction     = "down"
        self.frame_index   = 0
        self.timer         = 0.0
        self.finished      = False

    # ── loading ──────────────────────────────────────────────────────────
    def _frames_for(self, state: str, direction: str) -> list:
        key = (self.character, state, direction)
        cache = SpriteAnimation._frame_cache
        if key in cache:
            return cache[key]
        frames = []
        i = 0
        while True:
            path = os.path.join(self.assets_root, self.character, state,
                                f"{direction}_{i}.png")
            if not os.path.exists(path):
                break
            try:
                img = pygame.image.load(path).convert_alpha()
                scale = self.target_height / img.get_height()
                new_w = max(1, int(img.get_width() * scale))
                img = pygame.transform.smoothscale(img, (new_w, self.target_height))
                frames.append(img)
            except Exception:
                break
            i += 1
        cache[key] = frames
        return frames

    def has_state(self, state: str) -> bool:
        return len(self._frames_for(state, "down")) > 0

    # ── playback ─────────────────────────────────────────────────────────
    def set_state(self, state: str, direction: str) -> None:
        """Switches animation state/direction. Restarts frame counter only
        when the state actually changes, so looping states don't stutter."""
        if state != self.state:
            self.state       = state
            self.frame_index = 0
            self.timer        = 0.0
            self.finished     = False
        self.direction = direction

    def update(self, dt: float, speed_override: float = None) -> None:
        frames = self._frames_for(self.state, self.direction)
        if len(frames) <= 1:
            return
        speed = speed_override or self.DEFAULT_SPEEDS.get(self.state, 0.1)
        self.timer += dt
        while self.timer >= speed:
            self.timer -= speed
            if self.state in self.LOOPING_STATES:
                self.frame_index = (self.frame_index + 1) % len(frames)
            elif self.frame_index < len(frames) - 1:
                self.frame_index += 1
            else:
                self.finished = True
                break

    def get_frame(self):
        """Returns the current pygame.Surface for (state, direction), or
        None if that state has no artwork at all."""
        frames = self._frames_for(self.state, self.direction)
        if not frames:
            return None
        idx = min(self.frame_index, len(frames) - 1)
        return frames[idx]

    def get_frame_with_fallback(self):
        """Like get_frame(), but if the current state has no artwork for
        this direction (e.g. no 'shoot'/'hit'/'death' frames were provided),
        falls back to the walk/idle frame in the SAME direction instead of
        returning None — this keeps the character looking consistent rather
        than popping to a different art style mid-action."""
        frame = self.get_frame()
        if frame is not None:
            return frame
        for fallback_state in ("walk", "idle"):
            frames = self._frames_for(fallback_state, self.direction)
            if frames:
                return frames[0]
        return None
