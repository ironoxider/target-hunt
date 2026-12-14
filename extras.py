"""Pop-ups (a picture that slides in from a corner with a sound) and secret actions.

Both are set up per theme in theme.json, under "popups" and "secrets". See THEMES.md.
"""
import random
import webbrowser

import pygame

SLIDE_TIME = 0.15  # seconds to slide in, and to slide out

# Game events a pop-up can react to (see Game.event calls in game.py)
EVENTS = ("hit", "double_hit", "miss", "dog_laugh", "perfect_round", "round_start", "bonus_round", "game_over")


class Popup:
    """One pop-up definition loaded from the theme: picture, sound and placement."""

    def __init__(self, theme, spec):
        self.spec = spec
        self.name = spec.get("name", spec.get("image", "popup"))
        self.image = theme.load_image(spec.get("image"), spec.get("scale", 1.0)) if spec.get("image") else None
        self.sound = theme.load_sound(spec.get("sound")) if spec.get("sound") else None
        self.corner = spec.get("corner", "bottom_right")
        self.duration = float(spec.get("duration", 1.0))
        self.volume = float(spec.get("volume", 1.0))
        self.events = spec.get("events", [])
        self.chance = float(spec.get("chance", 1.0))
        self.cooldown = float(spec.get("cooldown", 15.0))


class PopupPlayer:
    """Shows one pop-up at a time and remembers cooldowns."""

    def __init__(self, theme, screen_size, enabled=True, rng=random):
        self.size = screen_size
        self.enabled = enabled
        self.rng = rng
        self.random_popups = [Popup(theme, s) for s in theme.data.get("popups", [])]
        self.current = None
        self.t = 0.0
        self.on_done = None
        self.cooldowns = {}

    @property
    def showing(self):
        return self.current is not None

    def event(self, name):
        """A game event happened: maybe show a pop-up that listens for it."""
        if not self.enabled or self.current:
            return
        for p in self.random_popups:
            if name in p.events and self.cooldowns.get(p.name, 0) <= 0 and self.rng.random() < p.chance:
                self.show(p)
                return

    def show(self, popup, on_done=None):
        """Show a pop-up now, replacing any that's showing. on_done runs when it has gone."""
        self.current = popup
        self.t = 0.0
        self.on_done = on_done
        self.cooldowns[popup.name] = popup.cooldown
        if popup.sound:
            popup.sound.set_volume(popup.volume)
            popup.sound.play()

    def total_time(self, popup):
        if not popup.image:  # sound only: wait for the sound, or the duration if longer
            sound_len = popup.sound.get_length() if popup.sound else 0
            return max(popup.duration, sound_len)
        return popup.duration + 2 * SLIDE_TIME

    def update(self, dt):
        for k in self.cooldowns:
            self.cooldowns[k] -= dt
        if self.current:
            self.t += dt
            if self.t >= self.total_time(self.current):
                done = self.on_done
                self.current, self.on_done = None, None
                if done:
                    done()

    def draw(self, surf):
        p = self.current
        if not p or not p.image:
            return
        w, h = self.size
        iw, ih = p.image.get_size()
        total = self.total_time(p)
        # 0 = hidden, 1 = fully in
        k = min(1.0, self.t / SLIDE_TIME, (total - self.t) / SLIDE_TIME)
        k = max(0.0, k)
        if p.corner == "center":
            img = pygame.transform.smoothscale(p.image, (max(1, round(iw * k)), max(1, round(ih * k))))
            surf.blit(img, img.get_rect(center=(w // 2, h // 2)))
            return
        left = p.corner.endswith("left")
        top = p.corner.startswith("top")
        x = 0 if left else w - iw
        # slide in from the bottom or top edge
        y = (-ih + ih * k) if top else (h - ih * k)
        surf.blit(p.image, (round(x), round(y)))


class Secret:
    def __init__(self, theme, spec):
        self.spec = spec
        self.trigger = spec.get("trigger")
        self.url = spec.get("url")
        self.popup = Popup(theme, spec) if (spec.get("image") or spec.get("sound")) else None
        self.only_when_laughing = spec.get("only_when_laughing", True)
        self.shots_needed = int(spec.get("shots", 3))
        area = spec.get("area", "sky_object")
        if isinstance(area, str):
            area = theme.data.get(area + "_rect")
        self.area = pygame.Rect(area) if area else None
        self.keys = [k.lower() for k in spec.get("keys", [])]
        self.progress = 0  # shots in a row inside the area


class SecretWatcher:
    """Watches shots and key presses for secret actions."""

    def __init__(self, theme, enabled=True):
        self.enabled = enabled
        self.secrets = [Secret(theme, s) for s in theme.data.get("secrets", [])]
        self.recent_keys = []

    def on_key(self, event):
        if not self.enabled:
            return None
        self.recent_keys.append(pygame.key.name(event.key).lower())
        del self.recent_keys[:-50]
        for s in self.secrets:
            if s.trigger == "key_code" and s.keys and self.recent_keys[-len(s.keys):] == s.keys:
                self.recent_keys.clear()
                return s
        return None

    def on_shot(self, pos, dog_rect=None, dog_laughing=False):
        if not self.enabled:
            return None
        for s in self.secrets:
            if s.trigger == "shoot_area" and s.area:
                if s.area.collidepoint(pos):
                    s.progress += 1
                    if s.progress >= s.shots_needed:
                        s.progress = 0
                        return s
                else:
                    s.progress = 0  # the shots have to be in a row
            elif s.trigger == "shoot_dog" and dog_rect and dog_rect.collidepoint(pos):
                if dog_laughing or not s.only_when_laughing:
                    return s
        return None


def open_link(url):
    """Minimise the game and open a web page in the default browser."""
    try:
        pygame.display.iconify()
    except pygame.error:
        pass
    try:
        webbrowser.open(url)
    except Exception as e:  # no browser available: carry on with the game
        print(f"[secret] could not open {url}: {e}")
