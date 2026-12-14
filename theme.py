"""Theme loading: images, sprite sheets and sounds come from a folder under themes/.

A theme folder holds a theme.json plus the files it names. A theme can say
"extends": "default" to borrow anything it doesn't provide itself, so a new
theme can be as small as one replacement sprite sheet.
See THEMES.md for the full format.
"""
import json
import os
import random

import pygame

from settings import THEMES_DIR, deep_merge


def list_themes():
    """Names of all theme folders that contain a theme.json, 'default' first."""
    names = []
    if os.path.isdir(THEMES_DIR):
        for name in sorted(os.listdir(THEMES_DIR)):
            if os.path.exists(os.path.join(THEMES_DIR, name, "theme.json")):
                names.append(name)
    if "default" in names:
        names.remove("default")
        names.insert(0, "default")
    return names


class SpriteSheet:
    """A set of named animations, each a list of frames.

    Frames come either from one sheet image cut into equal frames (left to right, top to
    bottom), or from separate image files (see Theme._sheet). Frames are drawn facing right;
    flipped copies are made for moving left.
    """

    def __init__(self, image, frame_w, frame_h, animations, fps=10, scale=1.0):
        cols = max(1, image.get_width() // frame_w)
        rows = max(1, image.get_height() // frame_h)
        frames = []
        for r in range(rows):
            for c in range(cols):
                frames.append(image.subsurface((c * frame_w, r * frame_h, frame_w, frame_h)).copy())
        anims = {}
        for name, indices in animations.items():
            picked = [frames[i] for i in indices if 0 <= i < len(frames)]
            if picked:
                anims[name] = picked
        self._setup(anims or {"default": frames}, fps, scale)

    @classmethod
    def from_images(cls, anims, fps=10, scale=1.0):
        """anims: animation name -> list of Surfaces. All frames are sized to match the first."""
        sheet = cls.__new__(cls)
        sheet._setup(anims, fps, scale)
        return sheet

    def _setup(self, anims, fps, scale):
        first = next(iter(anims.values()))[0]
        base = first.get_size()
        size = (max(1, round(base[0] * scale)), max(1, round(base[1] * scale)))
        self.fps = fps
        self.size = size
        self.anims = {}
        self.flipped = {}
        for name, frames in anims.items():
            frames = [f if f.get_size() == size else pygame.transform.scale(f, size) for f in frames]
            self.anims[name] = frames
            self.flipped[name] = [pygame.transform.flip(f, True, False) for f in frames]

    def has(self, anim):
        return anim in self.anims

    def frame(self, anim, t, flip=False, loop=True, fallback="fly"):
        """The frame of `anim` to show `t` seconds after it started."""
        table = self.flipped if flip else self.anims
        frames = table.get(anim) or table.get(fallback) or next(iter(table.values()))
        i = int(t * self.fps)
        i = i % len(frames) if loop else min(i, len(frames) - 1)
        return frames[i]


class Theme:
    def __init__(self, name, screen_size):
        self.name = name
        self.screen_size = screen_size
        self.dirs = []  # this theme first, then whatever it extends
        data = {}
        chain = []
        current = name
        while current and current not in chain:
            folder = os.path.join(THEMES_DIR, current)
            path = os.path.join(folder, "theme.json")
            if not os.path.exists(path):
                raise FileNotFoundError(f"Theme '{current}' not found at {path}")
            with open(path, encoding="utf-8") as f:
                chain.append((current, folder, json.load(f)))
            current = chain[-1][2].get("extends")
        for _, folder, d in reversed(chain):  # parent first, child overrides
            data = deep_merge(data, d)
            for key in ("target", "dog"):
                # Separate frame files replace a parent's sprite sheet completely, rather
                # than mixing with its frame numbers.
                if isinstance(d.get(key), dict) and "frames" in d[key]:
                    data[key] = d[key]
        self.dirs = [folder for _, folder, _ in chain]
        self.data = data
        self.title = data.get("name", name)

        w, h = screen_size
        self.ground_y = int(data.get("ground_y", h * 0.75))
        self.hud_color = tuple(data.get("hud_color", [255, 255, 255]))
        self.hud_accent = tuple(data.get("hud_accent", [255, 210, 60]))
        self.escape_tint = data.get("escape_tint")  # [r, g, b, alpha] or None
        self.sky_color = tuple(data.get("sky_color", [90, 160, 230]))
        self.player2_color = tuple(data.get("player2_color", [80, 210, 255]))

        self.background = self._image(data.get("background"), full_screen=True)
        self.foreground = self._image(data.get("foreground"), full_screen=True)
        self.crosshair = self._image(data.get("crosshair"))
        self.target = self._sheet(data.get("target", {}), "target")
        self.dog = self._sheet(data.get("dog", {}), "dog")

        # Menu: optional title text and a logo shown either side of it.
        self.menu_title = data.get("title", "TARGET HUNT")
        self.logo = self.load_image(data.get("logo")) if data.get("logo") else None
        if self.logo:
            size = int(data.get("logo_size", 110))
            self.logo = pygame.transform.smoothscale(self.logo, (size, round(self.logo.get_height() * size / self.logo.get_width())))

        # Bonus round: every few rounds, different targets worth more points.
        self.bonus = data.get("bonus_round") or None
        self.bonus_target = self.bonus_image = None
        if self.bonus:
            if self.bonus.get("target"):
                self.bonus_target = self._sheet(self.bonus["target"], "target")
            if self.bonus.get("image"):
                self.bonus_image = self.load_image(self.bonus["image"])
                if self.bonus_image:
                    size = int(self.bonus.get("image_size", 300))
                    img = self.bonus_image
                    img = pygame.transform.smoothscale(img, (size, round(img.get_height() * size / img.get_width())))
                    img.set_alpha(int(self.bonus.get("image_alpha", 110)))
                    self.bonus_image = img

        font_path = self.find(data["font"]) if data.get("font") else None
        self.font_path = font_path

        self.sounds = {}
        if pygame.mixer.get_init():
            for key, value in data.get("sounds", {}).items():
                files = value if isinstance(value, list) else [value]
                loaded = []
                for rel in files:
                    path = self.find(rel)
                    if path:
                        try:
                            loaded.append(pygame.mixer.Sound(path))
                        except pygame.error as e:
                            print(f"[theme] could not load sound {path}: {e}")
                if loaded:
                    self.sounds[key] = loaded

    # -- file lookup -------------------------------------------------------
    def find(self, rel):
        """Path of a theme file, looking in this theme then the ones it extends."""
        if not rel:
            return None
        for folder in self.dirs:
            path = os.path.join(folder, rel)
            if os.path.exists(path):
                return path
        print(f"[theme] missing file: {rel}")
        return None

    def _image(self, rel, full_screen=False):
        path = self.find(rel)
        if not path:
            return None
        img = pygame.image.load(path)
        img = img.convert_alpha() if pygame.display.get_surface() else img
        if full_screen and img.get_size() != self.screen_size:
            img = pygame.transform.smoothscale(img, self.screen_size)
        return img

    def _sheet(self, spec, label):
        if "frames" in spec:
            sheet = self._frames_from_files(spec, label)
            if sheet:
                return sheet
        path = self.find(spec.get("sheet"))
        if not path:
            # Placeholder so a half-finished theme still runs.
            img = pygame.Surface((64, 64), pygame.SRCALPHA)
            img.fill((255, 0, 255))
            return SpriteSheet(img, 64, 64, {}, 1)
        img = pygame.image.load(path)
        img = img.convert_alpha() if pygame.display.get_surface() else img
        return SpriteSheet(
            img,
            spec.get("frame_w", img.get_height()),
            spec.get("frame_h", img.get_height()),
            spec.get("animations", {}),
            spec.get("fps", 10),
            spec.get("scale", 1.0),
        )

    def _frames_from_files(self, spec, label):
        """Build animations from separate image files.

        "frames" is either a list of files (used for flying/walking), or a dict of
        animation name -> list of files.
        """
        frames = spec["frames"]
        if isinstance(frames, list):
            frames = {"fly" if label == "target" else "walk": frames}
        anims = {}
        for name, files in frames.items():
            if isinstance(files, str):
                files = [files]
            loaded = [self._image(f) for f in files]
            loaded = [img for img in loaded if img]
            if loaded:
                anims[name] = loaded
        if not anims:
            print(f"[theme] no {label} frame images found")
            return None
        return SpriteSheet.from_images(anims, spec.get("fps", 10), spec.get("scale", 1.0))

    def load_image(self, rel, scale=1.0):
        """A theme image at its own size (optionally scaled), or None if missing."""
        img = self._image(rel)
        if img and scale != 1.0:
            size = (round(img.get_width() * scale), round(img.get_height() * scale))
            img = pygame.transform.smoothscale(img, size)
        return img

    def load_sound(self, rel):
        """A theme sound, or None if missing or audio is off."""
        path = self.find(rel)
        if not path or not pygame.mixer.get_init():
            return None
        try:
            return pygame.mixer.Sound(path)
        except pygame.error as e:
            print(f"[theme] could not load sound {path}: {e}")
            return None

    # -- sound -------------------------------------------------------------
    def play(self, key, volume=1.0):
        """Play a sound by its key in theme.json. Silently does nothing if the theme has none."""
        options = self.sounds.get(key)
        if not options:
            return None
        sound = random.choice(options)
        sound.set_volume(volume)
        return sound.play()

    def stop(self, key):
        for sound in self.sounds.get(key, []):
            sound.stop()

    def font(self, size):
        return pygame.font.Font(self.font_path, size)
