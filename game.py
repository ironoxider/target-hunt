"""Game states and the main loop."""
import random

import pygame

from entities import Dog, Target
from extras import PopupPlayer, SecretWatcher, open_link
from gun_input import Calibration, PointerGun
from settings import CALIBRATION_PATH
from theme import Theme, list_themes

MENU, CALIBRATE, INTRO, WAVE, REACT, ROUND_END, GAME_OVER = (
    "menu", "calibrate", "intro", "wave", "react", "round_end", "game_over")

# Game modes
SOLO, TURNS, VERSUS = "solo", "turns", "versus"

# Player 2's steering keys in Shooter vs Flyer (arrows or WASD)
STEER_KEYS = {
    pygame.K_LEFT: (-1, 0), pygame.K_a: (-1, 0),
    pygame.K_RIGHT: (1, 0), pygame.K_d: (1, 0),
    pygame.K_UP: (0, -1), pygame.K_w: (0, -1),
    pygame.K_DOWN: (0, 1), pygame.K_s: (0, 1),
}

# Where the calibration targets appear, as fractions of the screen size.
CALIBRATION_POINTS = [(0.12, 0.15), (0.88, 0.15), (0.5, 0.5), (0.12, 0.85), (0.88, 0.85)]


class Button:
    def __init__(self, label, center, action):
        self.label, self.center, self.action = label, center, action
        self.rect = pygame.Rect(0, 0, 480, 48)
        self.rect.center = center


class Player:
    def __init__(self, name, short):
        self.name = name  # shown in messages, e.g. "PLAYER 1"
        self.short = short  # shown in the score bar, e.g. "P1"
        self.score = 0
        self.round = 0
        self.out = False  # Take Turns: failed a round


class Game:
    def __init__(self, settings, theme_name=None):
        self.settings = settings
        self.size = (settings["screen_width"], settings["screen_height"])
        pygame.init()
        try:
            pygame.mixer.init()
        except pygame.error as e:
            print(f"[audio] sound disabled: {e}")
        pygame.joystick.init()
        self.joysticks = [pygame.joystick.Joystick(i) for i in range(pygame.joystick.get_count())]

        flags = pygame.SCALED  # fixed game resolution, scaled to fit the window or screen
        if settings["fullscreen"]:
            flags |= pygame.FULLSCREEN
        self.screen = pygame.display.set_mode(self.size, flags)
        pygame.display.set_caption("Target Hunt")
        pygame.mouse.set_visible(False)
        self.clock = pygame.time.Clock()
        self.rng = random.Random()

        self.calibration = Calibration.load(CALIBRATION_PATH)
        self.gun = PointerGun(self.calibration, settings.get("aim_smoothing", 0.0))

        self.theme_names = list_themes()
        name = theme_name or settings["theme"]
        if name not in self.theme_names:
            print(f"[theme] '{name}' not found, using '{self.theme_names[0]}'")
            name = self.theme_names[0]
        self.load_theme(name)

        self.mode = SOLO
        self.players = [Player("PLAYER 1", "P1")]
        self.current = 0  # index of the player whose turn it is
        self.high_score = 0
        self.flash = 0.0
        self.paused = False  # set after a secret opens a web page
        self.flyer_message_time = 0.0  # Shooter vs Flyer: how long to keep showing "FLYER ESCAPED"
        self.ammo = 0  # reload mode: shots left in the magazine
        self.reload_timer = 0.0  # reload mode: seconds until the reload finishes
        self.message = ""
        self.bonus = False  # this round is the theme's bonus round
        self.running = True
        self.go_to_menu()

    # -- setup ---------------------------------------------------------------
    def load_theme(self, name):
        self.theme = Theme(name, self.size)
        self.dog = Dog(self.theme, self.size)
        self.popups = PopupPlayer(self.theme, self.size, self.settings["popups_enabled"], self.rng)
        self.secrets = SecretWatcher(self.theme, self.settings["secrets_enabled"])
        self.font_big = self.theme.font(64)
        self.font = self.theme.font(36)
        self.font_small = self.theme.font(26)
        self.targets = []

    def next_theme(self):
        i = (self.theme_names.index(self.theme.name) + 1) % len(self.theme_names)
        self.load_theme(self.theme_names[i])
        self.go_to_menu()

    # -- players ------------------------------------------------------------
    # score and round belong to whoever's turn it is (in Shooter vs Flyer, always the shooter).
    @property
    def player(self):
        return self.players[self.current]

    @property
    def score(self):
        return self.player.score

    @score.setter
    def score(self, value):
        self.player.score = value

    @property
    def round(self):
        return self.player.round

    @round.setter
    def round(self, value):
        self.player.round = value

    # -- state changes -------------------------------------------------------
    def set_state(self, state):
        self.state = state
        self.state_time = 0.0

    def go_to_menu(self):
        w, h = self.size
        items = [
            ("1 PLAYER", lambda: self.new_game(SOLO)),
            ("2 PLAYERS: TAKE TURNS", lambda: self.new_game(TURNS)),
            ("2 PLAYERS: SHOOTER VS FLYER", lambda: self.new_game(VERSUS)),
            ("CALIBRATE", self.start_calibration),
            ("THEME: " + self.theme.title, self.next_theme),
            ("QUIT", self.quit),
        ]
        top = int(h * 0.36)
        self.buttons = [Button(label, (w // 2, top + i * 58), action) for i, (label, action) in enumerate(items)]
        self.gun.keys_and_gamepads = True
        self.targets = []
        self.bonus = False
        self.dog.reset()
        self.set_state(MENU)

    def quit(self):
        self.running = False

    def new_game(self, mode=SOLO):
        self.mode = mode
        if mode == TURNS:
            self.players = [Player("PLAYER 1", "P1"), Player("PLAYER 2", "P2")]
        elif mode == VERSUS:
            self.players = [Player("SHOOTER", "SHOOT"), Player("FLYER", "FLY")]
        else:
            self.players = [Player("PLAYER 1", "P1")]
        self.current = 0
        # In Shooter vs Flyer the keyboard and gamepads steer player 2's bird, so they mustn't fire.
        self.gun.keys_and_gamepads = mode != VERSUS
        self.start_round()

    def start_round(self):
        g = self.settings["gameplay"]
        self.round += 1
        self.wave = 0
        self.results = []  # True/False per target this round
        self.ammo = self.settings["reload"]["magazine_size"]  # reload mode: full magazine each round
        self.reload_timer = 0.0
        self.speed = min(g["base_speed"] + g["speed_increase_per_round"] * (self.round - 1), g["max_speed"])
        self.hits_needed = min(g["hits_needed_start"] + (self.round - 1) // 2, g["hits_needed_max"],
                               g["targets_per_wave"] * g["waves_per_round"])
        self.targets = []
        bonus = self.theme.bonus
        every = int(bonus.get("every", 5)) if bonus else 0
        self.bonus = bool(bonus) and every > 0 and self.round % every == 0
        self.dog.start_intro()
        self.theme.play("round_start")
        if self.bonus:
            self.theme.play("bonus_round")
            self.popups.event("bonus_round")
        else:
            self.popups.event("round_start")
        self.set_state(INTRO)

    def start_wave(self):
        g = self.settings["gameplay"]
        sheet = self.theme.bonus_target if self.bonus else None
        self.targets = [Target(self.theme, self.size, self.speed, self.rng, sheet) for _ in range(g["targets_per_wave"])]
        if self.mode == VERSUS and self.targets:
            flyer = self.rng.choice(self.targets)
            flyer.controlled = True
            flyer.steer_speed = self.speed * g["flyer_speed"]
        self.shots = g["shots_per_wave"]
        self.wave_timer = g["wave_time"]
        self.escaping = False
        self.theme.play("spawn")
        self.set_state(WAVE)

    def end_wave(self):
        hits = [t for t in self.targets if t.state == Target.DOWN]
        if self.mode == VERSUS and any(t.controlled and t.state == Target.GONE for t in self.targets):
            self.players[1].score += self.settings["gameplay"]["flyer_points_per_escape"]
            self.flyer_message_time = 1.5
        self.results.extend([True] * len(hits) + [False] * (len(self.targets) - len(hits)))
        x = hits[-1].x if hits else self.size[0] / 2
        self.dog.start_reaction(len(hits), x)
        if len(hits) >= 2:
            self.popups.event("double_hit")
        elif not hits:
            self.popups.event("miss")
            self.popups.event("dog_laugh")
        self.set_state(REACT)

    def end_round(self):
        g = self.settings["gameplay"]
        hit_count = sum(self.results)
        self.passed = hit_count >= self.hits_needed
        if hit_count == len(self.results):
            self.score += g["perfect_round_bonus"]
            self.message = "PERFECT!  +%d" % g["perfect_round_bonus"]
            self.theme.play("perfect")
            self.popups.event("perfect_round")
        elif self.passed:
            self.message = "ROUND %d CLEAR" % self.round
            self.theme.play("round_clear")
        else:
            self.player.out = True
            if self.mode == TURNS and not all(p.out for p in self.players):
                self.message = "%s IS OUT" % self.player.name
            else:
                self.message = "GAME OVER"
            self.theme.play("game_over")
            self.popups.event("game_over")
        self.high_score = max([self.high_score] + [p.score for p in self.players])
        self.set_state(ROUND_END)

    def next_turn(self):
        """After a round: whose go is it next, or is the game over?"""
        if self.mode == TURNS:
            # Swap to the other player if they're still in, otherwise the same player goes again.
            order = [(self.current + 1) % len(self.players), self.current]
            for i in order:
                if not self.players[i].out:
                    self.current = i
                    self.start_round()
                    return
            self.set_state(GAME_OVER)
        elif self.passed:
            self.start_round()
        else:
            self.set_state(GAME_OVER)

    def winner_text(self):
        a, b = self.players
        if a.score == b.score:
            return "IT'S A TIE!"
        return "%s WINS!" % (a if a.score > b.score else b).name

    def start_calibration(self):
        self.cal_pairs = []
        self.set_state(CALIBRATE)

    # -- input ---------------------------------------------------------------
    def handle_event(self, event):
        if event.type == pygame.QUIT:
            self.running = False
            return
        if self.paused:
            if self.gun.is_trigger(event) or event.type == pygame.KEYDOWN:
                self.paused = False  # this shot or key only resumes the game
            return
        if event.type == pygame.KEYDOWN and self.state != CALIBRATE:
            secret = self.secrets.on_key(event)
            if secret:
                self.trigger_secret(secret)
        if event.type == pygame.KEYDOWN:
            if event.key == pygame.K_ESCAPE:
                if self.state == MENU:
                    self.running = False
                else:
                    self.go_to_menu()
            elif event.key == pygame.K_F11:
                pygame.display.toggle_fullscreen()
            elif self.state == MENU and event.key in (pygame.K_RETURN, pygame.K_1, pygame.K_KP1):
                self.new_game(SOLO)
            elif self.state == MENU and event.key in (pygame.K_2, pygame.K_KP2):
                self.new_game(TURNS)
            elif self.state == MENU and event.key in (pygame.K_3, pygame.K_KP3):
                self.new_game(VERSUS)
            elif self.state == MENU and event.key == pygame.K_c:
                self.start_calibration()
            elif self.state == MENU and event.key == pygame.K_t:
                self.next_theme()
            elif self.state == CALIBRATE and event.key == pygame.K_r:
                self.calibration.__init__()  # back to no correction
                self.calibration.save(CALIBRATION_PATH)
                self.go_to_menu()
        elif event.type == pygame.JOYDEVICEADDED:
            self.joysticks.append(pygame.joystick.Joystick(event.device_index))
        # Reload: right click, R, or Page Up/Down (sent by Wii Remote buttons through a
        # DolphinBar); not in Shooter vs Flyer, where the keyboard is player 2's.
        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 3:
            self.start_reload()
        elif (event.type == pygame.KEYDOWN and event.key in (pygame.K_r, pygame.K_PAGEUP, pygame.K_PAGEDOWN)
              and self.state != CALIBRATE and self.gun.keys_and_gamepads):
            self.start_reload()
        if self.gun.is_trigger(event):
            self.on_trigger()

    def on_trigger(self):
        aim = self.gun.aim()
        if self.state == CALIBRATE:
            self.theme.play("shot")
            w, h = self.size
            fx, fy = CALIBRATION_POINTS[len(self.cal_pairs)]
            self.cal_pairs.append((self.gun.raw_aim(), (fx * w, fy * h)))
            if len(self.cal_pairs) == len(CALIBRATION_POINTS):
                new = Calibration.from_points(self.cal_pairs)
                self.calibration.__init__(**new.to_dict())
                self.calibration.save(CALIBRATION_PATH)
                self.go_to_menu()
            return

        if (self.state == WAVE and self.reload_on and self.settings["reload"]["offscreen_reload"]
                and self.at_screen_edge(aim)):
            self.start_reload()  # light guns: shooting off the screen reloads
            return

        if self.state in (MENU, INTRO, REACT) or self.can_fire():
            # Every real shot is checked for secrets (out-of-ammo clicks in a wave don't count).
            secret = self.secrets.on_shot(aim, self.dog.hit_rect(), self.dog.laughing)
            if secret:
                self.trigger_secret(secret)

        if self.state == MENU:
            self.theme.play("shot")
            for b in self.buttons:
                if b.rect.collidepoint(aim):
                    b.action()
                    break
        elif self.state == INTRO:
            self.dog.skip()
        elif self.state == REACT:
            self.fire_effects()
        elif self.state == WAVE and self.can_fire():
            if self.reload_on:
                self.ammo -= 1
            else:
                self.shots -= 1
            self.fire_effects()
            pad = self.settings["hit_padding"]
            for target in reversed(self.targets):  # the one drawn on top is hit first
                if target.contains(aim, pad):
                    target.shoot()
                    self.score += self.points_per_hit()
                    self.popups.event("hit")
                    break
        elif self.state == WAVE and self.reload_on and not self.escaping:
            self.theme.play("empty")  # out of ammo, or still reloading
        elif self.state == GAME_OVER and self.state_time > 1.0:
            self.go_to_menu()

    def points_per_hit(self):
        points = self.settings["gameplay"]["points_per_hit"]
        if self.bonus:
            points = round(points * float(self.theme.bonus.get("points_multiplier", 2)))
        return points

    def read_steering(self):
        """Player 2's direction from arrows/WASD and any gamepad stick or d-pad, each -1..1."""
        x = y = 0.0
        pressed = pygame.key.get_pressed()
        for key, (dx, dy) in STEER_KEYS.items():
            if pressed[key]:
                x += dx
                y += dy
        for js in self.joysticks:
            try:
                if js.get_numaxes() >= 2:
                    ax, ay = js.get_axis(0), js.get_axis(1)
                    if abs(ax) > 0.25:
                        x += ax
                    if abs(ay) > 0.25:
                        y += ay
                if js.get_numhats() >= 1:
                    hx, hy = js.get_hat(0)
                    x += hx
                    y -= hy  # hat "up" is +1, screen "up" is -y
            except pygame.error:
                pass
        return (max(-1.0, min(1.0, x)), max(-1.0, min(1.0, y)))

    def trigger_secret(self, secret):
        """Show the secret's picture and sound (if any), then open its link (if any)."""
        def open_url():
            if secret.url:
                self.paused = True
                open_link(secret.url)
        if secret.popup:
            self.popups.show(secret.popup, on_done=open_url)
        else:
            open_url()

    # -- shooting and reloading ---------------------------------------------
    @property
    def reload_on(self):
        return bool(self.settings["reload"]["enabled"])

    def can_fire(self):
        """Would a trigger pull in a wave fire a real shot right now?"""
        if self.state != WAVE or self.escaping:
            return False
        if self.reload_on:
            return self.ammo > 0 and self.reload_timer <= 0
        return self.shots > 0

    def at_screen_edge(self, pos):
        w, h = self.size
        return pos[0] <= 1 or pos[1] <= 1 or pos[0] >= w - 2 or pos[1] >= h - 2

    def start_reload(self):
        if (self.reload_on and self.state in (INTRO, WAVE, REACT) and self.reload_timer <= 0
                and self.ammo < self.settings["reload"]["magazine_size"]):
            self.reload_timer = float(self.settings["reload"]["reload_time"])
            self.theme.play("reload")

    def fire_effects(self):
        self.theme.play("shot")
        if self.settings["shot_flash"]:
            self.flash = 0.06

    # -- update --------------------------------------------------------------
    def update(self, dt):
        self.gun.update(dt)
        if self.paused:
            return
        self.popups.update(dt)
        self.state_time += dt
        self.flash = max(0.0, self.flash - dt)
        self.dog.update(dt)
        self.flyer_message_time = max(0.0, self.flyer_message_time - dt)
        if self.reload_timer > 0:
            self.reload_timer -= dt
            if self.reload_timer <= 0:
                self.reload_timer = 0.0
                self.ammo = self.settings["reload"]["magazine_size"]
        if self.mode == VERSUS:
            steer = self.read_steering()
            for t in self.targets:
                t.steer = steer
        for t in self.targets:
            t.update(dt)

        if self.state == INTRO and not self.dog.busy:
            self.start_wave()
        elif self.state == WAVE:
            self.wave_timer -= dt
            flying = [t for t in self.targets if t.state == Target.FLYING]
            out_of_shots = not self.reload_on and self.shots == 0  # with reloading, only time runs out
            if flying and not self.escaping and (self.wave_timer <= 0 or out_of_shots):
                self.escaping = True
                for t in flying:
                    t.escape()
                self.theme.play("flyaway")
            if all(t.done for t in self.targets):
                self.end_wave()
        elif self.state == REACT and not self.dog.busy:
            self.wave += 1
            if self.wave >= self.settings["gameplay"]["waves_per_round"]:
                self.end_round()
            else:
                self.start_wave()
        elif self.state == ROUND_END and self.state_time > 2.5:
            self.next_turn()

    # -- drawing -------------------------------------------------------------
    def text(self, msg, font, center, color=None, shadow=True):
        color = color or self.theme.hud_color
        if shadow:
            s = font.render(msg, True, (0, 0, 0))
            self.screen.blit(s, s.get_rect(center=(center[0] + 3, center[1] + 3)))
        s = font.render(msg, True, color)
        self.screen.blit(s, s.get_rect(center=center))

    def draw(self):
        w, h = self.size
        th = self.theme
        if th.background:
            self.screen.blit(th.background, (0, 0))
        else:
            self.screen.fill(th.sky_color)
        if self.bonus and th.bonus_image and self.state != MENU:
            img = th.bonus_image
            self.screen.blit(img, img.get_rect(center=(w // 2, th.ground_y // 2)))
        if self.state == WAVE and self.escaping and th.escape_tint:
            tint = pygame.Surface(self.size, pygame.SRCALPHA)
            tint.fill(th.escape_tint)
            self.screen.blit(tint, (0, 0))

        for t in self.targets:
            t.draw(self.screen)
        if self.mode == VERSUS and self.state != MENU:
            self.draw_flyer_marker()
        self.dog.draw(self.screen, front_layer=False)
        if th.foreground:
            self.screen.blit(th.foreground, (0, 0))
        self.dog.draw(self.screen, front_layer=True)

        if self.state == MENU:
            self.draw_menu()
        elif self.state == CALIBRATE:
            self.draw_calibration()
        else:
            self.draw_hud()
            if self.state == INTRO and self.state_time < 2.5:
                if self.mode == TURNS:
                    self.text("%s" % self.player.name, self.font_big, (w // 2, h // 3 - 40), th.hud_accent)
                    self.text("ROUND %d" % self.round, self.font_big, (w // 2, h // 3 + 30))
                else:
                    self.text("ROUND %d" % self.round, self.font_big, (w // 2, h // 3))
                if self.bonus:
                    b = th.bonus
                    title = b.get("title", "BONUS ROUND!")
                    self.text(title, self.font, (w // 2, h // 3 + 64 + (30 if self.mode == TURNS else 0)), th.hud_accent)
                    mult = float(b.get("points_multiplier", 2))
                    if mult != 1:
                        self.text("Points x%g" % mult, self.font_small, (w // 2, h // 3 + 108 + (30 if self.mode == TURNS else 0)))
                if self.mode == VERSUS and self.round == 1:
                    self.text("FLYER: steer the P2 bird with arrows, WASD or a gamepad",
                              self.font_small, (w // 2, h // 3 + 60))
            elif self.flyer_message_time > 0:
                self.text("FLYER ESCAPED!  +%d" % self.settings["gameplay"]["flyer_points_per_escape"],
                          self.font, (w // 2, h // 3), self.theme.player2_color)
            elif self.state == WAVE and self.escaping and any(t.state == Target.ESCAPING for t in self.targets):
                self.text("FLEW AWAY", self.font_big, (w // 2, h // 3))
            elif self.state == ROUND_END:
                self.text(self.message, self.font_big, (w // 2, h // 3), th.hud_accent)
            elif self.state == GAME_OVER:
                if self.mode == SOLO:
                    self.text("GAME OVER", self.font_big, (w // 2, h // 3), th.hud_accent)
                    self.text("Score %d   Best %d" % (self.score, self.high_score), self.font, (w // 2, h // 3 + 64))
                else:
                    self.text(self.winner_text(), self.font_big, (w // 2, h // 3), th.hud_accent)
                    a, b = self.players
                    self.text("%s %d    %s %d" % (a.name, a.score, b.name, b.score),
                              self.font, (w // 2, h // 3 + 64))
                if self.state_time > 1.0:
                    self.text("Shoot to continue", self.font_small, (w // 2, h // 3 + 110))

        self.popups.draw(self.screen)
        if self.paused:
            shade = pygame.Surface(self.size, pygame.SRCALPHA)
            shade.fill((0, 0, 0, 170))
            self.screen.blit(shade, (0, 0))
            panel = pygame.Rect(0, 0, 520, 150)
            panel.center = (w // 2, h // 2)
            pygame.draw.rect(self.screen, (20, 20, 30), panel, border_radius=16)
            pygame.draw.rect(self.screen, th.hud_accent, panel, 4, border_radius=16)
            self.text("PAUSED", self.font_big, (w // 2, h // 2 - 30), th.hud_accent)
            self.text("Shoot or press a key to carry on", self.font_small, (w // 2, h // 2 + 30))
        if self.flash > 0:
            self.screen.fill((70, 70, 70), special_flags=pygame.BLEND_ADD)
        if self.settings["show_crosshair"] or self.state in (MENU, CALIBRATE):
            self.draw_crosshair(self.gun.raw_aim() if self.state == CALIBRATE else self.gun.aim())
        pygame.display.flip()

    def draw_menu(self):
        w, h = self.size
        title_y = int(h * 0.18)
        self.text(self.theme.menu_title, self.font_big, (w // 2, title_y), self.theme.hud_accent)
        logo = self.theme.logo
        if logo:
            half = self.font_big.size(self.theme.menu_title)[0] // 2 + 30 + logo.get_width() // 2
            for x in (w // 2 - half, w // 2 + half):
                self.screen.blit(logo, logo.get_rect(center=(x, title_y)))
        self.text("Shoot a button  |  1 2 3 start  C calibrate  T theme  Esc quit",
                  self.font_small, (w // 2, int(h * 0.27)))
        aim = self.gun.aim()
        for b in self.buttons:
            hover = b.rect.collidepoint(aim)
            box = pygame.Surface(b.rect.size, pygame.SRCALPHA)
            box.fill((0, 0, 0, 170 if hover else 110))
            self.screen.blit(box, b.rect)
            pygame.draw.rect(self.screen, self.theme.hud_accent if hover else self.theme.hud_color, b.rect, 3)
            self.text(b.label, self.font, b.rect.center, shadow=False)
        if self.high_score:
            self.text("Best %d" % self.high_score, self.font_small, (w // 2, h - 40))

    def draw_calibration(self):
        w, h = self.size
        shade = pygame.Surface(self.size, pygame.SRCALPHA)
        shade.fill((0, 0, 0, 150))
        self.screen.blit(shade, (0, 0))
        done = len(self.cal_pairs)
        self.text("CALIBRATION  %d / %d" % (done + 1, len(CALIBRATION_POINTS)), self.font, (w // 2, h // 2 - 120))
        self.text("Aim carefully and shoot the centre of the target", self.font_small, (w // 2, h // 2 - 80))
        self.text("Esc cancel   R reset to no correction", self.font_small, (w // 2, h // 2 + 90))
        fx, fy = CALIBRATION_POINTS[done]
        c = (int(fx * w), int(fy * h))
        for r, col in ((34, (255, 255, 255)), (24, (220, 40, 40)), (14, (255, 255, 255)), (6, (220, 40, 40))):
            pygame.draw.circle(self.screen, col, c, r)

    def draw_hud(self):
        w, h = self.size
        g = self.settings["gameplay"]
        bar = pygame.Rect(0, h - 64, w, 64)
        panel = pygame.Surface(bar.size, pygame.SRCALPHA)
        panel.fill((0, 0, 0, 140))
        self.screen.blit(panel, bar)
        cy = bar.centery
        self.text("R%d" % self.round, self.font, (50, cy), self.theme.hud_accent)

        # shots left
        if self.reload_on:
            capacity = self.settings["reload"]["magazine_size"]
            shots = self.ammo
        else:
            capacity = g["shots_per_wave"]
            shots = self.shots if self.state == WAVE else capacity
        step = min(22, 210 // max(1, capacity))  # squeeze big magazines into the space
        for i in range(capacity):
            r = pygame.Rect(100 + i * step, cy - 14, max(3, step - 10), 28)
            pygame.draw.rect(self.screen, self.theme.hud_accent if i < shots else (70, 70, 70), r, border_radius=4)
        if self.reload_on and self.reload_timer > 0:
            total_time = max(0.01, float(self.settings["reload"]["reload_time"]))
            done = 1 - self.reload_timer / total_time
            bar_w = capacity * step - 10
            pygame.draw.rect(self.screen, (70, 70, 70), (100, cy + 18, bar_w, 5))
            pygame.draw.rect(self.screen, self.theme.hud_accent, (100, cy + 18, round(bar_w * done), 5))
        if (self.reload_on and self.state == WAVE and self.ammo == 0 and self.reload_timer <= 0
                and int(self.state_time * 3) % 2 == 0):
            self.text("RELOAD!", self.font, (w // 2, h - 96), self.theme.hud_accent)

        # hit tracker for the round
        total = g["targets_per_wave"] * g["waves_per_round"]
        x0 = w // 2 - total * 14
        for i in range(total):
            c = (x0 + i * 28 + 14, cy)
            if i < len(self.results):
                color = (255, 80, 80) if self.results[i] else (90, 90, 90)
            else:
                color = (235, 235, 235)
            pygame.draw.circle(self.screen, color, c, 10)
        if self.state != MENU:
            mark_x = x0 + self.hits_needed * 28 - 1
            pygame.draw.line(self.screen, self.theme.hud_accent, (mark_x, cy - 20), (mark_x, cy + 20), 3)
        if len(self.players) == 1:
            self.text("%06d" % self.score, self.font, (w - 100, cy))
        else:
            # one line per player; the one whose turn it is is highlighted, players who are out are grey
            for i, p in enumerate(self.players):
                if self.mode == VERSUS:
                    color = self.theme.hud_accent if i == 0 else self.theme.player2_color
                elif p.out:
                    color = (130, 130, 130)
                else:
                    color = self.theme.hud_accent if i == self.current else self.theme.hud_color
                self.text("%s %06d" % (p.short, p.score), self.font_small, (w - 95, cy - 12 + i * 24), color)

    def draw_flyer_marker(self):
        """A coloured "P2" arrow above player 2's bird."""
        color = self.theme.player2_color
        for t in self.targets:
            if t.controlled and t.state in (Target.FLYING, Target.ESCAPING):
                x, y = round(t.x), round(t.y - t.h / 2 - 8)
                pygame.draw.polygon(self.screen, color, [(x - 9, y - 12), (x + 9, y - 12), (x, y)])
                self.text("P2", self.font_small, (x, y - 26), color)

    def draw_crosshair(self, pos):
        x, y = int(pos[0]), int(pos[1])
        if self.theme.crosshair:
            self.screen.blit(self.theme.crosshair, self.theme.crosshair.get_rect(center=(x, y)))
            return
        for color, width in (((0, 0, 0), 5), ((255, 255, 255), 2)):
            pygame.draw.circle(self.screen, color, (x, y), 18, width)
            pygame.draw.line(self.screen, color, (x - 28, y), (x - 8, y), width)
            pygame.draw.line(self.screen, color, (x + 8, y), (x + 28, y), width)
            pygame.draw.line(self.screen, color, (x, y - 28), (x, y - 8), width)
            pygame.draw.line(self.screen, color, (x, y + 8), (x, y + 28), width)

    # -- main loop -----------------------------------------------------------
    def tick(self, dt, events):
        for event in events:
            self.handle_event(event)
        self.update(min(dt, 0.05))
        self.draw()

    def run(self):
        while self.running:
            dt = self.clock.tick(self.settings["fps"]) / 1000.0
            self.tick(dt, pygame.event.get())
        pygame.quit()
