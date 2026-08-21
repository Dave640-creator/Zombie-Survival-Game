# ui.py — HUD, menus, kill feed, combo, boss bar, weapon HUD, pause

import pygame
import math
import random
from settings import *
from bullet import get_font


def draw_panel(surface, rect, title=None, title_color=WHITE,
               border_color=PANEL_BORDER, bg_color=PANEL_BG,
               bg_alpha=PANEL_BG_ALPHA, radius=PANEL_RADIUS):
    """Draws a translucent boxed HUD panel (frame + optional header label).
    Returns (content_x, content_y) — where inner content should start."""
    panel = pygame.Surface((rect.width, rect.height), pygame.SRCALPHA)
    pygame.draw.rect(panel, (*bg_color, bg_alpha), panel.get_rect(), border_radius=radius)
    pygame.draw.rect(panel, (*border_color, 255), panel.get_rect(), 2, border_radius=radius)
    surface.blit(panel, rect.topleft)
    content_y = rect.y + 10
    if title:
        font  = get_font("consolas", 12, bold=True)
        label = font.render(title, True, title_color)
        surface.blit(label, (rect.x + 12, rect.y + 8))
        pygame.draw.line(surface, border_color,
                         (rect.x + 10, rect.y + 26), (rect.right - 10, rect.y + 26), 1)
        content_y = rect.y + 34
    return rect.x + 12, content_y


def draw_skull_icon(surface, cx, cy, r, color=(210, 40, 40)):
    """Small skull glyph used as a branding accent."""
    pygame.draw.circle(surface, color, (cx, cy - r * 0.15), r)
    pygame.draw.rect(surface, color, (cx - r * 0.55, cy, r * 1.1, r * 0.6), border_radius=2)
    eye_r = max(1, int(r * 0.22))
    pygame.draw.circle(surface, PANEL_BG, (int(cx - r * 0.35), int(cy - r * 0.15)), eye_r)
    pygame.draw.circle(surface, PANEL_BG, (int(cx + r * 0.35), int(cy - r * 0.15)), eye_r)
    for i in range(3):
        tx = cx - r * 0.4 + i * r * 0.4
        pygame.draw.line(surface, PANEL_BG, (tx, cy + r * 0.6), (tx, cy + r * 0.85), 2)


def draw_perk_choice(surface: pygame.Surface, perks: list) -> None:
    """Full-screen overlay offering 3 perk choices (keys 1/2/3) after a
    wave clear. Gameplay is frozen by the caller while this is shown."""
    overlay = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT), pygame.SRCALPHA)
    overlay.fill((5, 8, 10, 210))
    surface.blit(overlay, (0, 0))

    title_font = get_font("impact", 34)
    title = title_font.render("CHOOSE A PERK", True, (120, 220, 255))
    surface.blit(title, (SCREEN_WIDTH // 2 - title.get_width() // 2, 90))
    sub_font = get_font("consolas", 15, bold=True)
    sub = sub_font.render("Press 1, 2, or 3 to select", True, LIGHT_GRAY)
    surface.blit(sub, (SCREEN_WIDTH // 2 - sub.get_width() // 2, 134))

    card_w, card_h = 240, 260
    gap = 30
    total_w = card_w * 3 + gap * 2
    start_x = SCREEN_WIDTH // 2 - total_w // 2
    y = SCREEN_HEIGHT // 2 - card_h // 2 + 20

    key_font  = get_font("impact", 30)
    name_font = get_font("consolas", 18, bold=True)
    desc_font = get_font("consolas", 13, bold=False)

    pulse = abs(math.sin(pygame.time.get_ticks() * 0.003))
    for i, perk in enumerate(perks):
        x = start_x + i * (card_w + gap)
        rect = pygame.Rect(x, y, card_w, card_h)
        accent = (int(80 + 60 * pulse), int(190 + 40 * pulse), 255)

        card = pygame.Surface((card_w, card_h), pygame.SRCALPHA)
        pygame.draw.rect(card, (15, 22, 28, 235), card.get_rect(), border_radius=10)
        pygame.draw.rect(card, accent, card.get_rect(), 3, border_radius=10)
        surface.blit(card, (x, y))

        # Key badge
        key_circle = (x + card_w // 2, y + 44)
        pygame.draw.circle(surface, accent, key_circle, 26)
        pygame.draw.circle(surface, (10, 14, 18), key_circle, 22)
        key_label = key_font.render(str(i + 1), True, WHITE)
        surface.blit(key_label, (key_circle[0] - key_label.get_width() // 2,
                                 key_circle[1] - key_label.get_height() // 2))

        name_label = name_font.render(perk["name"], True, accent)
        surface.blit(name_label, (x + card_w // 2 - name_label.get_width() // 2, y + 90))

        # Word-wrapped description
        words = perk["desc"].split(" ")
        lines, cur = [], ""
        for w in words:
            test = (cur + " " + w).strip()
            if desc_font.size(test)[0] > card_w - 30:
                lines.append(cur)
                cur = w
            else:
                cur = test
        if cur:
            lines.append(cur)
        for li, line in enumerate(lines):
            ltxt = desc_font.render(line, True, LIGHT_GRAY)
            surface.blit(ltxt, (x + card_w // 2 - ltxt.get_width() // 2, y + 130 + li * 20))

        pygame.draw.rect(surface, (30, 40, 46),
                         (x + 14, y + card_h - 34, card_w - 28, 1))


class KillFeed:
    def __init__(self):
        self._entries: list[dict] = []

    def add(self, text: str, color: tuple = WHITE) -> None:
        self._entries.insert(0, {"text": text, "color": color, "timer": 3.0})

    def update(self, dt: float) -> None:
        for e in self._entries:
            e["timer"] -= dt
        self._entries = [e for e in self._entries if e["timer"] > 0]

    def draw(self, surface: pygame.Surface) -> None:
        font = get_font("consolas", 13, bold=True)
        x = SCREEN_WIDTH - HUD_MARGIN - 230
        y = TITLE_BAR_HEIGHT + HUD_MARGIN + 122 + 34 + 46 * len(ENEMY_ROSTER) + 14
        for e in self._entries[:6]:
            ratio = min(1.0, e["timer"] / 0.6)
            color = tuple(max(0, min(255, int(c * ratio))) for c in e["color"])
            label = font.render(e["text"], True, color)
            surface.blit(label, (x, y))
            y += 18


class ComboDisplay:
    def __init__(self):
        self.combo = 0
        self.timer = 0.0
        self._flash = 0.0

    def register_kill(self) -> None:
        self.combo += 1
        self.timer  = COMBO_WINDOW
        self._flash = 0.3

    def update(self, dt: float) -> int:
        self._flash = max(0.0, self._flash - dt)
        if self.timer > 0:
            self.timer -= dt
        else:
            self.combo = 0
        return max(1, self.combo)

    def draw(self, surface: pygame.Surface) -> None:
        if self.combo < 2:
            return
        cx = SCREEN_WIDTH // 2
        cy = SCREEN_HEIGHT - 130

        heat  = min(COMBO_MAX, self.combo) / COMBO_MAX
        color = (255, int(200 - 160 * heat), 20)
        if self._flash > 0:
            color = (255, 255, 100)

        font_big = get_font("impact", 44)
        label  = font_big.render(f"x{self.combo}  COMBO!", True, color)
        shadow = font_big.render(f"x{self.combo}  COMBO!", True, (0, 0, 0))
        surface.blit(shadow, (cx - label.get_width() // 2 + 2, cy + 2))
        surface.blit(label,  (cx - label.get_width() // 2, cy))

        bar_w = 170
        ratio = max(0.0, self.timer / COMBO_WINDOW)
        pygame.draw.rect(surface, DARK_GRAY, (cx - bar_w // 2, cy + 50, bar_w, 6))
        pygame.draw.rect(surface, color,     (cx - bar_w // 2, cy + 50,
                                               int(bar_w * ratio), 6))


class BossHealthBar:
    def __init__(self):
        self._boss = None

    def set_boss(self, zombie) -> None:
        self._boss = zombie

    def update(self) -> None:
        if self._boss and (self._boss.dying or not self._boss.alive):
            self._boss = None

    def draw(self, surface: pygame.Surface) -> None:
        if not self._boss or self._boss.dying:
            return
        bar_w = 600
        bar_h = 22
        x = SCREEN_WIDTH // 2 - bar_w // 2
        y = TITLE_BAR_HEIGHT + 10
        pygame.draw.rect(surface, (0, 0, 0), (x - 2, y - 2, bar_w + 4, bar_h + 4))
        pygame.draw.rect(surface, DARK_RED, (x, y, bar_w, bar_h))
        ratio   = self._boss.hp / self._boss.max_hp
        filled  = int(bar_w * ratio)
        pulse   = abs(math.sin(pygame.time.get_ticks() * 0.003)) * 30
        pygame.draw.rect(surface, (min(255, 180 + int(pulse)), 0, 0),
                         (x, y, filled, bar_h))
        pygame.draw.rect(surface, (255, 80, 80), (x, y, filled, bar_h // 3))
        pygame.draw.rect(surface, WHITE, (x, y, bar_w, bar_h), 2)
        font  = get_font("impact", 22)
        label = font.render(f"★  BOSS  {self._boss.hp}/{self._boss.max_hp}  ★", True, WHITE)
        surface.blit(label, (SCREEN_WIDTH // 2 - label.get_width() // 2, y + 28))


class HUD:
    def __init__(self):
        self._popup_messages: list[dict] = []
        self._wave_flash  = 0.0
        self._wave_num    = 1
        self.kill_feed    = KillFeed()
        self.combo        = ComboDisplay()
        self.boss_bar     = BossHealthBar()
        self._break_visible = False
        self._break_ratio   = 0.0
        self._wave_bonus    = 0
        self._wave_bonus_timer = 0.0

    def wave_announcement(self, wave: int) -> None:
        self._wave_flash = 3.0
        self._wave_num   = wave

    def show_wave_bonus(self, bonus: int) -> None:
        self._wave_bonus       = bonus
        self._wave_bonus_timer = 2.5

    def add_popup(self, text: str, color: tuple = WHITE, duration: float = 1.5) -> None:
        self._popup_messages.append({
            "text": text, "color": color,
            "timer": duration, "max": duration, "y_offset": 0.0
        })

    def set_wave_break(self, in_break: bool, ratio: float) -> None:
        self._break_visible = in_break
        self._break_ratio   = ratio

    def update(self, dt: float) -> None:
        self._wave_flash = max(0.0, self._wave_flash - dt)
        self._wave_bonus_timer = max(0.0, self._wave_bonus_timer - dt)
        alive = []
        for m in self._popup_messages:
            m["timer"]    -= dt
            m["y_offset"] -= 48 * dt
            if m["timer"] > 0:
                alive.append(m)
        self._popup_messages = alive
        self.kill_feed.update(dt)
        self.combo.update(dt)
        self.boss_bar.update()

    def draw(self, surface: pygame.Surface, player, wave: int,
             elapsed: float, score: int, high_score: int) -> None:
        self._draw_title_bar(surface, wave)
        self._draw_health_panel(surface, player)
        self._draw_weapon_panel(surface, player)
        self._draw_wave_score_panel(surface, wave, elapsed, score, high_score)
        self._draw_enemy_types_panel(surface)
        self._draw_controls_panel(surface)
        self._draw_wave_flash(surface)
        self._draw_popups(surface)
        self._draw_wave_break(surface)
        self._draw_wave_bonus(surface)
        self.kill_feed.draw(surface)
        self.combo.draw(surface)
        self.boss_bar.draw(surface)

        if player.reloading:
            self._draw_reload_bar(surface, player)
        if player.speed_boost_timer > 0:
            self._draw_speed_indicator(surface, player)

    # ── Top title bar ("DEAD ZONE | ZOMBIE SURVIVAL") ──────────────────────────
    def _draw_title_bar(self, surface, wave: int) -> None:
        bar = pygame.Surface((SCREEN_WIDTH, TITLE_BAR_HEIGHT), pygame.SRCALPHA)
        pygame.draw.rect(bar, (*PANEL_BG, 225), bar.get_rect())
        surface.blit(bar, (0, 0))
        pygame.draw.line(surface, RED, (0, TITLE_BAR_HEIGHT), (SCREEN_WIDTH, TITLE_BAR_HEIGHT), 2)

        cy = TITLE_BAR_HEIGHT // 2
        draw_skull_icon(surface, 26, cy, 11)

        title = get_font("impact", 24).render("DEAD ZONE", True, RED)
        surface.blit(title, (46, cy - title.get_height() // 2))
        sep_x = 46 + title.get_width() + 14
        sep = get_font("consolas", 16, bold=True).render("|", True, GRAY)
        surface.blit(sep, (sep_x, cy - sep.get_height() // 2))
        sub = get_font("consolas", 14, bold=True).render("ZOMBIE SURVIVAL", True, LIGHT_GRAY)
        surface.blit(sub, (sep_x + 18, cy - sub.get_height() // 2))

        is_boss = (wave % BOSS_WAVE_INTERVAL == 0)
        if is_boss:
            pulse = abs(math.sin(pygame.time.get_ticks() * 0.004))
            wtxt  = get_font("consolas", 13, bold=True).render(
                "★ BOSS WAVE ACTIVE ★", True, (int(200 + 55 * pulse), 30, 30))
            surface.blit(wtxt, (SCREEN_WIDTH - wtxt.get_width() - 20, cy - wtxt.get_height() // 2))

    # ── Health panel (top-left) ─────────────────────────────────────────────────
    def _draw_health_panel(self, surface, player) -> None:
        rect = pygame.Rect(HUD_MARGIN, TITLE_BAR_HEIGHT + HUD_MARGIN, 300, 66)
        cx, cy = draw_panel(surface, rect, title="HEALTH", title_color=LIGHT_GRAY)

        bar_w = rect.width - 24
        bar_h = 22
        bx, by = cx, cy + 4
        pygame.draw.rect(surface, BLACK, (bx - 2, by - 2, bar_w + 4, bar_h + 4))
        pygame.draw.rect(surface, DARK_GRAY, (bx, by, bar_w, bar_h))

        ratio  = player.hp / player.max_hp
        filled = int(bar_w * ratio)
        if ratio > 0.6:
            bar_color = (40, 200, 60)
        elif ratio > 0.3:
            bar_color = (220, 160, 0)
        else:
            pulse = abs(math.sin(pygame.time.get_ticks() * 0.005)) * 50
            bar_color = (min(255, 200 + int(pulse)), 20, 20)

        if filled > 0:
            pygame.draw.rect(surface, bar_color, (bx, by, filled, bar_h))
            pygame.draw.rect(surface, tuple(max(0, min(255, c + 50)) for c in bar_color),
                             (bx, by, filled, bar_h // 3))
        pygame.draw.rect(surface, WHITE, (bx, by, bar_w, bar_h), 2)
        hp_text = get_font("consolas", 13, bold=True).render(
            f"{player.hp}/{player.max_hp}", True, WHITE)
        surface.blit(hp_text, (bx + bar_w // 2 - hp_text.get_width() // 2, by + 3))

    # ── Weapon + grenades panel (below health) ───────────────────────────────────
    def _draw_weapon_panel(self, surface, player) -> None:
        w = player.weapon
        rect = pygame.Rect(HUD_MARGIN, TITLE_BAR_HEIGHT + HUD_MARGIN + 76, 300, 178)
        cx, cy = draw_panel(surface, rect)

        accent = w.color_accent
        name_label = get_font("consolas", 15, bold=True).render(
            f"[{player.weapon_index + 1}] {w.name}", True, accent)
        surface.blit(name_label, (cx, cy))
        cy += 22

        bul_w = 7 if w.kind == "shotgun" else 9
        bul_h = 18 if w.kind == "shotgun" else 22
        gap   = 4 if w.mag_size <= 8 else 3
        for i in range(w.mag_size):
            bxi = cx + i * (bul_w + gap)
            byi = cy
            if i < w.bullets_in_mag:
                pygame.draw.rect(surface, (int(accent[0] * 0.7), int(accent[1] * 0.7),
                                            int(accent[2] * 0.7)), (bxi, byi, bul_w, 5))
                pygame.draw.rect(surface, accent, (bxi, byi + 5, bul_w, bul_h - 5))
            else:
                pygame.draw.rect(surface, (40, 40, 40), (bxi, byi, bul_w, bul_h))
            pygame.draw.rect(surface, GRAY, (bxi, byi, bul_w, bul_h), 1)
        cy += bul_h + 8

        mag_color = accent if w.mags_left > 1 else RED
        mag_text = get_font("consolas", 13, bold=True).render(
            f"MAGS: {w.mags_left}", True, mag_color)
        surface.blit(mag_text, (cx, cy))
        other_names = [f"[{i+1}] {wp.name.title()}" for i, wp in enumerate(player.weapons)
                       if i != player.weapon_index]
        hint = get_font("consolas", 11, bold=False).render(
            "  ".join(other_names), True, GRAY)
        surface.blit(hint, (cx, cy + 16))
        cy += 32

        pygame.draw.line(surface, PANEL_BORDER, (cx - 2, cy), (rect.right - 10, cy), 1)
        cy += 10

        nade_color = ORANGE if player.grenades > 0 else GRAY
        pygame.draw.circle(surface, (60, 40, 10), (cx + 8, cy + 8), 9)
        pygame.draw.circle(surface, nade_color, (cx + 8, cy + 8), 7)
        pygame.draw.rect(surface, (30, 20, 5), (cx + 6, cy, 4, 4))
        label = get_font("consolas", 14, bold=True).render(
            f"[F] GRENADES: {player.grenades}", True, nade_color)
        surface.blit(label, (cx + 24, cy))
        if player.grenade_cooldown > 0:
            ratio = 1.0 - player.grenade_cooldown / GRENADE_COOLDOWN
            bar_w = rect.width - 48
            pygame.draw.rect(surface, DARK_GRAY, (cx + 24, cy + 20, bar_w, 5))
            pygame.draw.rect(surface, ORANGE,    (cx + 24, cy + 20, int(bar_w * ratio), 5))

    def _draw_reload_bar(self, surface, player) -> None:
        cx    = SCREEN_WIDTH // 2
        cy    = SCREEN_HEIGHT - 90
        bar_w = 200
        label = get_font("consolas", 20, bold=True).render("RELOADING...", True, ORANGE)
        surface.blit(label, (cx - label.get_width() // 2, cy - 30))
        pygame.draw.rect(surface, BLACK, (cx - bar_w // 2 - 2, cy - 2, bar_w + 4, 18))
        pygame.draw.rect(surface, DARK_GRAY, (cx - bar_w // 2, cy, bar_w, 14))
        filled = int(bar_w * player.reload_progress)
        if filled > 0:
            pygame.draw.rect(surface, player.weapon.color_accent,
                             (cx - bar_w // 2, cy, filled, 14))
        pygame.draw.rect(surface, WHITE, (cx - bar_w // 2, cy, bar_w, 14), 2)

    # ── Wave / time / score / best panel (top-right) ────────────────────────────
    def _draw_wave_score_panel(self, surface, wave: int, elapsed: float,
                                score: int, high_score: int) -> None:
        rect = pygame.Rect(SCREEN_WIDTH - HUD_MARGIN - 260,
                            TITLE_BAR_HEIGHT + HUD_MARGIN, 260, 112)
        cx, cy = draw_panel(surface, rect)

        font_l = get_font("consolas", 20, bold=True)
        font_s = get_font("consolas", 13, bold=True)

        surface.blit(font_s.render("WAVE", True, LIGHT_GRAY), (cx, cy + 2))
        wtxt = font_l.render(str(wave), True, ORANGE)
        surface.blit(wtxt, (rect.right - 22 - wtxt.get_width(), cy - 3))
        cy += 26

        mins, secs = int(elapsed) // 60, int(elapsed) % 60
        surface.blit(font_s.render("TIME", True, LIGHT_GRAY), (cx, cy + 2))
        ttxt = font_l.render(f"{mins:02d}:{secs:02d}", True, CYAN)
        surface.blit(ttxt, (rect.right - 22 - ttxt.get_width(), cy - 3))
        cy += 30

        pygame.draw.line(surface, PANEL_BORDER, (cx - 2, cy), (rect.right - 10, cy), 1)
        cy += 8

        surface.blit(font_s.render("SCORE", True, LIGHT_GRAY), (cx, cy + 2))
        stxt = font_s.render(f"{score}", True, WHITE)
        surface.blit(stxt, (rect.right - 22 - stxt.get_width(), cy))
        cy += 18
        surface.blit(font_s.render("BEST", True, LIGHT_GRAY), (cx, cy + 2))
        btxt = font_s.render(f"{high_score}", True, YELLOW)
        surface.blit(btxt, (rect.right - 22 - btxt.get_width(), cy))

    # ── Enemy types reference panel (right side) ─────────────────────────────────
    def _draw_enemy_types_panel(self, surface) -> None:
        top = TITLE_BAR_HEIGHT + HUD_MARGIN + 122
        row_h = 46
        rect = pygame.Rect(SCREEN_WIDTH - HUD_MARGIN - 260, top,
                            260, 34 + row_h * len(ENEMY_ROSTER))
        cx, cy = draw_panel(surface, rect, title="ENEMY TYPES", title_color=LIGHT_GRAY)

        font_name = get_font("consolas", 13, bold=True)
        font_stat = get_font("consolas", 11, bold=False)
        for z in ENEMY_ROSTER:
            icon_c = (cx + 16, cy + 16)
            pygame.draw.circle(surface, tuple(max(0, c - 40) for c in z["color"]),
                               icon_c, 15)
            pygame.draw.circle(surface, z["color"], icon_c, 12)
            pygame.draw.circle(surface, WHITE, icon_c, 15, 1)

            tx = cx + 38
            surface.blit(font_name.render(z["name"].upper(), True, z["color"]), (tx, cy))
            surface.blit(font_stat.render(f"HP: {z['hp']}", True, LIGHT_GRAY), (tx, cy + 16))
            surface.blit(font_stat.render(f"SPD: {z['spd_label']}", True, LIGHT_GRAY),
                         (tx + 90, cy + 16))
            cy += row_h

    # ── Controls reminder panel (bottom-left, always visible in-game) ────────────
    def _draw_controls_panel(self, surface) -> None:
        controls = [
            ("W A S D", "Move"),
            ("MOUSE",   "Aim / Shoot"),
            ("SPACE",   "Dodge Roll"),
            ("V",       "Melee"),
            ("R",       "Reload"),
            ("F",       "Grenade"),
            ("1 2 3",   "Switch Weapon"),
        ]
        row_h = 21
        rect = pygame.Rect(HUD_MARGIN, SCREEN_HEIGHT - HUD_MARGIN - (34 + row_h * len(controls)),
                            210, 34 + row_h * len(controls))
        cx, cy = draw_panel(surface, rect, title="CONTROLS", title_color=LIGHT_GRAY)

        font_key = get_font("consolas", 12, bold=True)
        font_act = get_font("consolas", 12, bold=False)
        for key, action in controls:
            badge = font_key.render(key, True, YELLOW)
            surface.blit(badge, (cx, cy))
            act = font_act.render(action, True, LIGHT_GRAY)
            surface.blit(act, (cx + 78, cy))
            cy += row_h

    def _draw_wave_flash(self, surface) -> None:
        if self._wave_flash <= 0:
            return
        is_boss = (self._wave_num % BOSS_WAVE_INTERVAL == 0)
        text    = f"★  BOSS WAVE {self._wave_num}  ★" if is_boss else f"—  WAVE  {self._wave_num}  —"
        color   = RED if is_boss else ORANGE

        if self._wave_flash > 2.0:
            alpha_ratio = 3.0 - self._wave_flash
        elif self._wave_flash < 0.6:
            alpha_ratio = self._wave_flash / 0.6
        else:
            alpha_ratio = 1.0

        font   = get_font("impact", 64)
        label  = font.render(text, True, color)
        shadow = font.render(text, True, BLACK)
        scale  = 0.7 + 0.3 * alpha_ratio
        w2 = max(1, int(label.get_width()  * scale))
        h2 = max(1, int(label.get_height() * scale))
        label  = pygame.transform.scale(label,  (w2, h2))
        shadow = pygame.transform.scale(shadow, (w2, h2))
        cx = SCREEN_WIDTH  // 2 - w2 // 2
        cy = SCREEN_HEIGHT // 3
        surface.blit(shadow, (cx + 3, cy + 3))
        surface.blit(label,  (cx, cy))

    def _draw_popups(self, surface) -> None:
        cx     = SCREEN_WIDTH // 2
        base_y = SCREEN_HEIGHT // 2 - 80
        font   = get_font("consolas", 20, bold=True)
        for m in self._popup_messages:
            ratio = min(1.0, m["timer"] / m["max"])
            color = tuple(max(0, min(255, int(c * ratio))) for c in m["color"])
            label = font.render(m["text"], True, color)
            y     = base_y + int(m["y_offset"])
            surface.blit(label, (cx - label.get_width() // 2, y))

    def _draw_wave_break(self, surface) -> None:
        if not self._break_visible or self._break_ratio <= 0:
            return
        font_l = get_font("impact", 40)
        font_s = get_font("consolas", 18, bold=True)
        secs   = int(self._break_ratio * WAVE_BREAK_DURATION) + 1
        label  = font_l.render("WAVE CLEARED!", True, GREEN)
        sub    = font_s.render(f"Next wave in  {secs}s...", True, LIGHT_GRAY)
        cx, cy = SCREEN_WIDTH // 2, SCREEN_HEIGHT // 2 - 40
        surface.blit(label, (cx - label.get_width() // 2, cy))
        surface.blit(sub,   (cx - sub.get_width()   // 2, cy + 52))
        bar_w = 300
        pygame.draw.rect(surface, DARK_GRAY, (cx - bar_w // 2, cy + 82, bar_w, 10))
        pygame.draw.rect(surface, GREEN,
                         (cx - bar_w // 2, cy + 82,
                          int(bar_w * (1.0 - self._break_ratio)), 10))
        pygame.draw.rect(surface, WHITE, (cx - bar_w // 2, cy + 82, bar_w, 10), 2)

    def _draw_wave_bonus(self, surface) -> None:
        if self._wave_bonus_timer <= 0 or self._wave_bonus <= 0:
            return
        ratio  = self._wave_bonus_timer / 2.5
        color  = (int(255 * ratio), int(220 * ratio), 0)
        font   = get_font("impact", 32)
        label  = font.render(f"SPEED CLEAR BONUS  +{self._wave_bonus}", True, color)
        cx     = SCREEN_WIDTH // 2
        surface.blit(label, (cx - label.get_width() // 2, SCREEN_HEIGHT // 2 + 20))

    def _draw_speed_indicator(self, surface, player) -> None:
        pulse = abs(math.sin(pygame.time.get_ticks() * 0.005))
        color = (int(100 + 155 * pulse), int(220 + 35 * pulse), int(80 + 80 * pulse))
        label = get_font("consolas", 14, bold=True).render(
            f"⚡ SPEED  {player.speed_boost_timer:.1f}s", True, color)
        surface.blit(label, (HUD_MARGIN + 4,
                             TITLE_BAR_HEIGHT + HUD_MARGIN + 76 + 178 + 8))


# ─── Menu ─────────────────────────────────────────────────────────────────────
class MenuScreen:
    def __init__(self):
        self._pulse = 0.0
        self._bg_zombies = [(random.randint(0, SCREEN_WIDTH),
                             random.randint(0, SCREEN_HEIGHT),
                             random.uniform(0, math.tau),
                             random.uniform(20, 50))
                            for _ in range(14)]

    def update(self, dt: float) -> None:
        self._pulse += dt * 2.2
        new_bz = []
        for (x, y, ang, spd) in self._bg_zombies:
            nx = x + math.cos(ang) * spd * dt
            ny = y + math.sin(ang) * spd * dt
            if nx < -60: nx = SCREEN_WIDTH  + 40
            if nx > SCREEN_WIDTH + 60: nx = -40
            if ny < -60: ny = SCREEN_HEIGHT + 40
            if ny > SCREEN_HEIGHT + 60: ny = -40
            new_bz.append((nx, ny, ang, spd))
        self._bg_zombies = new_bz

    def draw(self, surface: pygame.Surface, high_score: int) -> None:
        surface.fill((6, 9, 12))
        for col in range(0, SCREEN_WIDTH, 80):
            pygame.draw.line(surface, (16, 22, 16), (col, 0), (col, SCREEN_HEIGHT))
        for row in range(0, SCREEN_HEIGHT, 80):
            pygame.draw.line(surface, (16, 22, 16), (0, row), (SCREEN_WIDTH, row))

        for (x, y, ang, spd) in self._bg_zombies:
            a = 32
            pygame.draw.circle(surface, (0, a, 0), (int(x), int(y)), 24)
            pygame.draw.circle(surface, (0, a // 2, 0), (int(x), int(y)), 18)
            pygame.draw.circle(surface, (40, 0, 0), (int(x) + 7, int(y) - 6), 4)
            pygame.draw.circle(surface, (40, 0, 0), (int(x) - 7, int(y) - 6), 4)

        title  = get_font("impact", 90).render("DEAD ZONE", True, RED)
        shadow = get_font("impact", 90).render("DEAD ZONE", True, (50, 0, 0))
        tx = SCREEN_WIDTH // 2 - title.get_width() // 2
        ty = SCREEN_HEIGHT // 5
        surface.blit(shadow, (tx + 5, ty + 5))
        surface.blit(title,  (tx, ty))
        sub = get_font("impact", 36).render("ZOMBIE SURVIVAL", True, ORANGE)
        surface.blit(sub, (SCREEN_WIDTH // 2 - sub.get_width() // 2, ty + 100))
        pygame.draw.line(surface, (60, 0, 0),
                         (SCREEN_WIDTH // 2 - 200, ty + 142),
                         (SCREEN_WIDTH // 2 + 200, ty + 142), 2)

        pa    = int(180 + 75 * math.sin(self._pulse))
        start = get_font("consolas", 28, bold=True).render(
            "[ ENTER ]  START GAME", True, (pa, pa, 0))
        surface.blit(start, (SCREEN_WIDTH // 2 - start.get_width() // 2,
                              SCREEN_HEIGHT // 2 + 40))
        quit_t = get_font("consolas", 18, bold=True).render("[ Q ]  QUIT", True, GRAY)
        surface.blit(quit_t, (SCREEN_WIDTH // 2 - quit_t.get_width() // 2,
                               SCREEN_HEIGHT // 2 + 90))

        ctrl_x = SCREEN_WIDTH // 2 - 280
        ctrl_y = SCREEN_HEIGHT * 3 // 4 - 20
        pygame.draw.rect(surface, BLACK,     (ctrl_x - 10, ctrl_y - 10, 560, 150))
        pygame.draw.rect(surface, (40, 40, 40), (ctrl_x - 10, ctrl_y - 10, 560, 150), 2)
        controls = [
            ("WASD / ARROWS", "Move"),
            ("MOUSE + LMB",   "Shoot"),
            ("SPACE",         "Dodge Roll"),
            ("V",             "Melee"),
            ("R",             "Reload"),
            ("1 / 2 / 3",     "Switch weapon"),
            ("F",             "Throw Grenade"),
            ("ESC",           "Pause"),
        ]
        font_ctrl = get_font("consolas", 13, bold=True)
        for i, (key, action) in enumerate(controls):
            col = i % 2; row = i // 2
            cx2 = ctrl_x + col * 280
            cy2 = ctrl_y + row * 22
            surface.blit(font_ctrl.render(key,        True, YELLOW),     (cx2, cy2))
            surface.blit(font_ctrl.render(f"— {action}", True, LIGHT_GRAY),
                         (cx2 + 90, cy2))

        if high_score > 0:
            hs = get_font("consolas", 20, bold=True).render(
                f"★  BEST SCORE:  {high_score}", True, YELLOW)
            surface.blit(hs, (SCREEN_WIDTH // 2 - hs.get_width() // 2,
                               SCREEN_HEIGHT - 50))


class PauseScreen:
    def draw(self, surface: pygame.Surface) -> None:
        overlay = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT), pygame.SRCALPHA)
        overlay.fill((0, 0, 0, 160))
        surface.blit(overlay, (0, 0))
        cx = SCREEN_WIDTH // 2
        label  = get_font("impact", 72).render("PAUSED", True, WHITE)
        shadow = get_font("impact", 72).render("PAUSED", True, (40, 40, 40))
        surface.blit(shadow, (cx - label.get_width() // 2 + 3, SCREEN_HEIGHT // 3 + 3))
        surface.blit(label,  (cx - label.get_width() // 2,     SCREEN_HEIGHT // 3))
        for text, color, y in [
            ("[ ESC ]  Resume",    YELLOW,     SCREEN_HEIGHT // 2 + 20),
            ("[ M ]  Main Menu",   LIGHT_GRAY, SCREEN_HEIGHT // 2 + 60),
        ]:
            t = get_font("consolas", 22, bold=True).render(text, True, color)
            surface.blit(t, (cx - t.get_width() // 2, y))


class GameOverScreen:
    def __init__(self):
        self._pulse = 0.0

    def update(self, dt: float) -> None:
        self._pulse += dt * 2.8

    def draw(self, surface: pygame.Surface, score: int, high_score: int,
             wave: int, elapsed: float, new_record: bool, kills: int = 0) -> None:
        overlay = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT), pygame.SRCALPHA)
        overlay.fill((0, 0, 0, 210))
        surface.blit(overlay, (0, 0))
        cx = SCREEN_WIDTH // 2

        title  = get_font("impact", 74).render("YOU DIED", True, RED)
        shadow = get_font("impact", 74).render("YOU DIED", True, (60, 0, 0))
        surface.blit(shadow, (cx - title.get_width() // 2 + 4, SCREEN_HEIGHT // 6 + 4))
        surface.blit(title,  (cx - title.get_width() // 2,     SCREEN_HEIGHT // 6))

        mins = int(elapsed) // 60
        secs = int(elapsed) % 60
        y    = SCREEN_HEIGHT // 4 + 10
        for text, color in [
            (f"SCORE     {score:>7}", WHITE),
            (f"WAVE      {wave:>7}", ORANGE),
            (f"KILLS     {kills:>7}", RED),
            (f"TIME      {mins:02d}:{secs:02d}     ", CYAN),
            (f"BEST      {high_score:>7}", YELLOW),
        ]:
            label = get_font("consolas", 20, bold=True).render(text, True, color)
            surface.blit(label, (cx - label.get_width() // 2, y))
            y += 38

        if new_record:
            t = self._pulse
            rc = (int(200 + 55 * math.sin(t)), int(200 + 55 * math.sin(t + 1)), 0)
            rec = get_font("impact", 38).render("★  NEW RECORD!  ★", True, rc)
            surface.blit(rec, (cx - rec.get_width() // 2, y + 8))
            y += 52

        pa   = int(170 + 85 * math.sin(self._pulse))
        play = get_font("consolas", 20, bold=True).render(
            "[ ENTER ]  Play Again", True, (pa, pa, 0))
        menu = get_font("consolas", 20, bold=True).render(
            "[ M ]  Main Menu", True, LIGHT_GRAY)
        surface.blit(play, (cx - play.get_width() // 2, SCREEN_HEIGHT - 110))
        surface.blit(menu, (cx - menu.get_width() // 2, SCREEN_HEIGHT - 70))