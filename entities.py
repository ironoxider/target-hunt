"""The flying targets and the dog."""
import math
import random

import pygame


class Target:
    FLYING, HIT, FALLING, DOWN, ESCAPING, GONE = range(6)

    def __init__(self, theme, screen_size, speed, rng=random, sheet=None):
        self.theme = theme
        self.sheet = sheet or theme.target  # a bonus round can bring its own targets
        self.rng = rng
        w, _ = screen_size
        self.w, self.h = self.sheet.size
        self.top_limit = 20 + self.h / 2
        self.bottom_limit = theme.ground_y - self.h / 2
        self.left_limit = self.w / 2
        self.right_limit = w - self.w / 2
        self.x = rng.uniform(w * 0.15, w * 0.85)
        self.y = theme.ground_y + self.h / 2  # starts hidden in the grass
        self.speed = speed
        self.state = Target.FLYING
        self.t = 0.0  # time since the current state began, drives the animation
        self.turn_in = 0.0
        angle = rng.uniform(math.radians(-150), math.radians(-30))  # mostly upward
        self.vx, self.vy = math.cos(angle) * speed, math.sin(angle) * speed
        self.facing_left = self.vx < 0
        self.controlled = False  # True: player 2 steers this one (Shooter vs Flyer)
        self.steer = (0.0, 0.0)  # player 2's stick/keys direction, set by the game each frame
        self.steer_speed = speed
        self._pick_next_turn()

    def _pick_next_turn(self):
        self.turn_in = self.rng.uniform(0.6, 1.6)

    def _set_state(self, state):
        self.state = state
        self.t = 0.0

    @property
    def rect(self):
        return pygame.Rect(round(self.x - self.w / 2), round(self.y - self.h / 2), self.w, self.h)

    @property
    def done(self):
        return self.state in (Target.DOWN, Target.GONE)

    def contains(self, point, padding=0):
        return self.state == Target.FLYING and self.rect.inflate(padding * 2, padding * 2).collidepoint(point)

    def shoot(self):
        self._set_state(Target.HIT)
        self.theme.play("hit")

    def escape(self):
        if self.state == Target.FLYING:
            self._set_state(Target.ESCAPING)
            self.vx = self.rng.uniform(-0.2, 0.2) * self.speed
            self.vy = -max(self.speed * 1.3, 300)

    def update(self, dt):
        self.t += dt
        if self.state == Target.FLYING:
            self.turn_in -= dt
            steering = False
            if self.controlled:
                sx, sy = self.steer
                length = (sx * sx + sy * sy) ** 0.5
                if length > 0.2:  # with no input it keeps going the way it was heading
                    steering = True
                    k = self.steer_speed / max(length, 1.0)
                    self.vx, self.vy = sx * k, sy * k
            elif self.turn_in <= 0:
                angle = math.atan2(self.vy, self.vx) + self.rng.uniform(-1.4, 1.4)
                self.vx, self.vy = math.cos(angle) * self.speed, math.sin(angle) * self.speed
                self._pick_next_turn()
            self.x += self.vx * dt
            self.y += self.vy * dt
            # At an edge, birds bounce off. A bird player 2 is steering stops at the edge
            # instead, so it doesn't jitter back and forth while they push against it.
            if self.x < self.left_limit or self.x > self.right_limit:
                if not steering:
                    self.vx = -self.vx
                self.x = min(max(self.x, self.left_limit), self.right_limit)
            if self.y < self.top_limit:
                if not steering:
                    self.vy = abs(self.vy)
                self.y = self.top_limit
            if self.y > self.bottom_limit and self.t > 0.8:  # let it climb out of the grass first
                if not steering:
                    self.vy = -abs(self.vy)
                self.y = self.bottom_limit
            self.facing_left = self.vx < 0
        elif self.state == Target.HIT:
            if self.t > 0.45:
                self._set_state(Target.FALLING)
                self.theme.play("fall")
        elif self.state == Target.FALLING:
            self.y += 380 * dt
            if self.y - self.h / 2 > self.theme.ground_y:
                self._set_state(Target.DOWN)
                self.theme.stop("fall")
                self.theme.play("land")
        elif self.state == Target.ESCAPING:
            self.x += self.vx * dt
            self.y += self.vy * dt
            if self.y + self.h < 0:
                self._set_state(Target.GONE)

    def draw(self, surf):
        if self.done:
            return
        anim = {
            Target.FLYING: "fly",
            Target.ESCAPING: "escape",
            Target.HIT: "hit",
            Target.FALLING: "fall",
        }[self.state]
        frame = self.sheet.frame(anim, self.t, flip=self.facing_left)
        surf.blit(frame, frame.get_rect(center=(round(self.x), round(self.y))))


class Dog:
    """The helper that walks in at the start of a round and pops up after each wave."""

    IDLE, WALK, SNIFF, JUMP, RISE, SHOW, SINK = range(7)

    def __init__(self, theme, screen_size):
        self.theme = theme
        self.sheet = theme.dog
        self.screen_w, self.screen_h = screen_size
        self.w, self.h = self.sheet.size
        self.reset()

    def reset(self):
        self.state = Dog.IDLE
        self.anim = "walk"
        self.t = 0.0
        self.in_front = False  # True: drawn in front of the grass
        self.x = -self.w
        self.bottom = self.screen_h
        self.script = []
        self.vy = 0.0

    @property
    def busy(self):
        return self.state != Dog.IDLE

    # -- scripted sequences -------------------------------------------------
    def start_intro(self):
        """Walk in, sniff around, then leap into the grass."""
        self.reset()
        self.in_front = True
        self.bottom = self.theme.ground_y + (self.screen_h - self.theme.ground_y) * 0.7
        self.script = [
            (Dog.WALK, self.screen_w * 0.22),
            (Dog.SNIFF, 0.8),
            (Dog.WALK, self.screen_w * 0.40),
            (Dog.SNIFF, 0.7),
            (Dog.JUMP, None),
        ]
        self._next()

    def start_reaction(self, hits, x):
        """Pop up from the grass at x: holding up the catch, or laughing if there wasn't one."""
        self.reset()
        self.x = min(max(x, self.w / 2), self.screen_w - self.w / 2)
        self.bottom = self.theme.ground_y + self.h
        if hits <= 0:
            self.anim, sound, hold = "laugh", "laugh", 1.6
        else:
            self.anim = "hold_two" if hits >= 2 and self.sheet.has("hold_two") else "hold_one"
            sound, hold = "dog_happy", 1.1
        self.script = [(Dog.RISE, sound), (Dog.SHOW, hold), (Dog.SINK, None)]
        self._next()

    def skip(self):
        """End whatever the dog is doing (used when the player shoots during the intro)."""
        self.reset()

    def _next(self):
        if not self.script:
            self.state = Dog.IDLE
            return
        self.state, self.arg = self.script.pop(0)
        self.t = 0.0
        if self.state == Dog.WALK:
            self.anim = "walk"
        elif self.state == Dog.SNIFF:
            self.anim = "sniff"
            self.theme.play("sniff")
        elif self.state == Dog.JUMP:
            self.anim = "jump"
            self.vy = -560
            self.theme.play("bark")
        elif self.state == Dog.RISE and self.arg:
            self.theme.play(self.arg)

    def update(self, dt):
        self.t += dt
        if self.state == Dog.WALK:
            self.x += 140 * dt
            if self.x >= self.arg:
                self._next()
        elif self.state in (Dog.SNIFF, Dog.SHOW):
            if self.t >= self.arg:
                self._next()
        elif self.state == Dog.JUMP:
            self.x += 90 * dt
            self.vy += 1300 * dt
            self.bottom += self.vy * dt
            if self.vy > 0:
                self.in_front = False  # past the top of the leap: drop behind the grass
            if self.bottom - self.h > self.theme.ground_y:
                self._next()
        elif self.state == Dog.RISE:
            target = self.theme.ground_y + self.h * 0.12
            self.bottom = max(target, self.bottom - 320 * dt)
            if self.bottom <= target:
                self._next()
        elif self.state == Dog.SINK:
            self.bottom += 320 * dt
            if self.bottom - self.h > self.theme.ground_y:
                self._next()

    @property
    def laughing(self):
        return self.anim == "laugh" and self.state in (Dog.RISE, Dog.SHOW, Dog.SINK)

    def hit_rect(self):
        """The part of the dog that can be seen (and shot), or None."""
        if self.state == Dog.IDLE:
            return None
        rect = pygame.Rect((0, 0), self.sheet.size)
        rect.midbottom = (round(self.x), round(self.bottom))
        if not self.in_front:  # hidden below the grass line
            rect = rect.clip(pygame.Rect(0, 0, self.screen_w, self.theme.ground_y))
        return rect if rect.height > 0 else None

    def draw(self, surf, front_layer):
        if self.state == Dog.IDLE or self.in_front != front_layer:
            return
        frame = self.sheet.frame(self.anim, self.t, fallback="walk")
        surf.blit(frame, frame.get_rect(midbottom=(round(self.x), round(self.bottom))))
