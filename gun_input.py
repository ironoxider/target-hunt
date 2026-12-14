"""Input layer: the game only asks "where is the gun aimed?" and "was the trigger pulled?".

Any input device works as long as it provides those two things. Most DIY and
commercial light guns (GUN4IR, Samco, Sinden, Wii Remote mapping tools) show up
on the computer as a mouse, so PointerGun covers them with no extra code.

To add a different device (for example a Wii Remote read directly, or an
OpenCV camera tracking an IR dot), write a subclass of GunInput and select it
in main.py.
"""
import json
import os

import pygame


class Calibration:
    """Corrects aim with a per-axis straight-line fit: actual = scale * raw + offset."""

    def __init__(self, sx=1.0, ox=0.0, sy=1.0, oy=0.0):
        self.sx, self.ox, self.sy, self.oy = sx, ox, sy, oy

    def apply(self, raw):
        return (self.sx * raw[0] + self.ox, self.sy * raw[1] + self.oy)

    @staticmethod
    def _fit(raws, actuals):
        n = len(raws)
        mean_r = sum(raws) / n
        mean_a = sum(actuals) / n
        var = sum((r - mean_r) ** 2 for r in raws)
        if var < 1e-6:  # all shots at the same spot: only correct the offset
            return 1.0, mean_a - mean_r
        scale = sum((r - mean_r) * (a - mean_a) for r, a in zip(raws, actuals)) / var
        return scale, mean_a - scale * mean_r

    @classmethod
    def from_points(cls, pairs):
        """pairs: list of ((raw_x, raw_y), (target_x, target_y))."""
        sx, ox = cls._fit([p[0][0] for p in pairs], [p[1][0] for p in pairs])
        sy, oy = cls._fit([p[0][1] for p in pairs], [p[1][1] for p in pairs])
        return cls(sx, ox, sy, oy)

    def to_dict(self):
        return {"sx": self.sx, "ox": self.ox, "sy": self.sy, "oy": self.oy}

    @classmethod
    def load(cls, path):
        if os.path.exists(path):
            try:
                with open(path, encoding="utf-8") as f:
                    return cls(**json.load(f))
            except (ValueError, TypeError) as e:
                print(f"[calibration] ignoring bad file {path}: {e}")
        return cls()

    def save(self, path):
        with open(path, "w", encoding="utf-8") as f:
            json.dump(self.to_dict(), f, indent=2)


class GunInput:
    """Interface every input device provides."""

    def __init__(self, calibration):
        self.calibration = calibration

    def raw_aim(self):
        """Aim point before calibration, in game-screen pixels."""
        raise NotImplementedError

    def aim(self):
        return self.calibration.apply(self.raw_aim())

    def is_trigger(self, event):
        """True if this pygame event is a trigger pull."""
        raise NotImplementedError


class PointerGun(GunInput):
    """Mouse, or any light gun that acts as a mouse. Also accepts Space and gamepad buttons as the trigger."""

    TRIGGER_KEYS = (pygame.K_SPACE,)

    SNAP = 40  # pixels: a bigger jump than this is a real move, not a wobble, so follow at once

    def __init__(self, calibration, smoothing=0.0):
        super().__init__(calibration)
        # Turned off in Shooter vs Flyer, where the keyboard and gamepads belong to player 2.
        self.keys_and_gamepads = True
        # 0 = follow the pointer exactly; up to about 0.9 = steadier but a little behind.
        # Steadies the shake of a Wii Remote or other handheld pointer.
        self.smoothing = max(0.0, min(0.95, float(smoothing)))
        self._pos = None

    def _jumped(self, x, y):
        px, py = self._pos
        return abs(x - px) > self.SNAP or abs(y - py) > self.SNAP

    def update(self, dt):
        """Call once a frame: moves the smoothed aim towards the pointer."""
        x, y = pygame.mouse.get_pos()
        if self._pos is None or self.smoothing <= 0 or self._jumped(x, y):
            self._pos = (x, y)
            return
        keep = self.smoothing ** (dt * 60)  # the same feel at any frame rate
        px, py = self._pos
        self._pos = (px * keep + x * (1 - keep), py * keep + y * (1 - keep))

    def raw_aim(self):
        x, y = pygame.mouse.get_pos()
        if self._pos is None or self.smoothing <= 0 or self._jumped(x, y):
            return (x, y)  # light guns jump the pointer and fire at once: use where it is now
        return (round(self._pos[0]), round(self._pos[1]))

    def is_trigger(self, event):
        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            return True
        if not self.keys_and_gamepads:
            return False
        if event.type == pygame.KEYDOWN and event.key in self.TRIGGER_KEYS:
            return True
        if event.type == pygame.JOYBUTTONDOWN:
            return True
        return False
