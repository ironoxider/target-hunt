"""Generates the placeholder 'default' and 'night' themes: simple drawn sprites and synthesized sounds.

Run it again any time to rebuild them:   python tools/make_themes.py
Your own themes are never touched; only themes/default and themes/night are written.
"""
import json
import math
import os
import random
import struct
import wave

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
import pygame  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
THEMES = os.path.join(ROOT, "themes")
W, H = 960, 720
GROUND_Y = 540
RATE = 22050


# ---------------------------------------------------------------- sound ----
def write_wav(path, samples):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with wave.open(path, "wb") as f:
        f.setnchannels(1)
        f.setsampwidth(2)
        f.setframerate(RATE)
        f.writeframes(b"".join(struct.pack("<h", int(max(-1, min(1, s)) * 30000)) for s in samples))


def osc(kind, phase):
    p = phase % 1.0
    if kind == "square":
        return 1.0 if p < 0.5 else -1.0
    if kind == "triangle":
        return 4 * abs(p - 0.5) - 1
    if kind == "saw":
        return 2 * p - 1
    return math.sin(2 * math.pi * p)


def sweep(f0, f1, dur, kind="square", vol=0.35, decay=0.0, attack=0.005):
    """A tone gliding from f0 to f1 Hz."""
    out, phase, n = [], 0.0, int(dur * RATE)
    for i in range(n):
        t = i / RATE
        f = f0 + (f1 - f0) * (i / n)
        phase += f / RATE
        env = min(1.0, t / attack) * math.exp(-decay * t) * min(1.0, (n - i) / (0.01 * RATE))
        out.append(osc(kind, phase) * vol * env)
    return out


def noise(dur, vol=0.5, decay=20.0, smooth=0.0, rng=random.Random(1)):
    out, last = [], 0.0
    for i in range(int(dur * RATE)):
        v = rng.uniform(-1, 1)
        last = last * smooth + v * (1 - smooth)  # crude low-pass
        out.append(last * vol * math.exp(-decay * i / RATE))
    return out


def silence(dur):
    return [0.0] * int(dur * RATE)


def mix(*tracks):
    n = max(len(t) for t in tracks)
    return [sum(t[i] for t in tracks if i < len(t)) for i in range(n)]


def notes(seq, kind="square", vol=0.3, gap=0.02):
    """seq: list of (frequency or 0 for rest, seconds)."""
    out = []
    for f, d in seq:
        out += sweep(f, f, d - gap, kind, vol) if f else silence(d - gap)
        out += silence(gap)
    return out


def default_sounds(folder):
    s = os.path.join(folder, "sounds")
    write_wav(os.path.join(s, "shot.wav"), mix(noise(0.3, 0.8, 18, 0.3), sweep(120, 40, 0.25, "sine", 0.6, 12)))
    write_wav(os.path.join(s, "hit.wav"), notes([(880, 0.06), (1320, 0.1)], "square", 0.25))
    write_wav(os.path.join(s, "fall.wav"), sweep(1400, 250, 0.9, "square", 0.18))
    write_wav(os.path.join(s, "land.wav"), mix(sweep(90, 40, 0.25, "sine", 0.8, 14), noise(0.15, 0.3, 30, 0.8)))
    write_wav(os.path.join(s, "flyaway.wav"), sweep(300, 1100, 0.3, "square", 0.2) + sweep(300, 1100, 0.3, "square", 0.2))
    write_wav(os.path.join(s, "spawn.wav"), sweep(1800, 2600, 0.07, "sine", 0.3) + silence(0.05) + sweep(1800, 2600, 0.07, "sine", 0.3))
    write_wav(os.path.join(s, "round_start.wav"), notes([(523, 0.13), (659, 0.13), (784, 0.13), (1047, 0.13), (0, 0.08), (784, 0.13), (1047, 0.4)]))
    write_wav(os.path.join(s, "round_clear.wav"), notes([(784, 0.12), (988, 0.12), (1175, 0.12), (1568, 0.35)], "triangle", 0.4))
    write_wav(os.path.join(s, "perfect.wav"), notes([(1047, 0.1), (1319, 0.1), (1568, 0.1), (2093, 0.1)] * 2 + [(2093, 0.4)], "square", 0.22))
    write_wav(os.path.join(s, "game_over.wav"), notes([(784, 0.3), (659, 0.3), (523, 0.3), (392, 0.7)], "triangle", 0.4))
    write_wav(os.path.join(s, "dog_happy.wav"), notes([(660, 0.08), (990, 0.16)], "triangle", 0.4))
    laugh = []
    for i in range(5):
        laugh += sweep(420 - i * 15, 340 - i * 15, 0.11, "square", 0.22) + silence(0.07)
    write_wav(os.path.join(s, "laugh.wav"), laugh)
    bark = mix(sweep(320, 200, 0.12, "saw", 0.35), noise(0.12, 0.25, 15, 0.5))
    write_wav(os.path.join(s, "bark.wav"), bark + silence(0.08) + bark)
    write_wav(os.path.join(s, "sniff.wav"), noise(0.08, 0.3, 10, 0.9) + silence(0.08) + noise(0.08, 0.3, 10, 0.9))


def night_sounds(folder):
    s = os.path.join(folder, "sounds")
    write_wav(os.path.join(s, "shot.wav"), sweep(1600, 180, 0.22, "square", 0.28))  # "pew"
    write_wav(os.path.join(s, "spawn.wav"), sweep(3200, 4200, 0.05, "sine", 0.25) * 3)
    write_wav(os.path.join(s, "round_start.wav"), notes([(392, 0.18), (466, 0.18), (587, 0.18), (0, 0.06), (554, 0.18), (784, 0.5)], "triangle", 0.4))


# --------------------------------------------------------------- images ----
def gradient(surf, top, bottom, y0=0, y1=None):
    y1 = y1 or surf.get_height()
    for y in range(y0, y1):
        k = (y - y0) / max(1, y1 - y0)
        pygame.draw.line(surf, [round(a + (b - a) * k) for a, b in zip(top, bottom)], (0, y), (surf.get_width(), y))


def hills(surf, color, base_y, amp, seed):
    rng = random.Random(seed)
    phase = rng.uniform(0, 6)
    pts = [(0, H)]
    for x in range(0, W + 20, 20):
        y = base_y - amp * (0.6 * math.sin(x / 140 + phase) + 0.4 * math.sin(x / 57 + phase * 2))
        pts.append((x, y))
    pts.append((W, H))
    pygame.draw.polygon(surf, color, pts)


def make_background(path, night=False):
    surf = pygame.Surface((W, H))
    if night:
        gradient(surf, (12, 10, 40), (60, 40, 90), 0, GROUND_Y)
        rng = random.Random(7)
        for _ in range(120):
            pygame.draw.circle(surf, (230, 230, 255), (rng.randrange(W), rng.randrange(GROUND_Y - 60)), rng.choice((1, 1, 2)))
        pygame.draw.circle(surf, (245, 240, 210), (780, 120), 56)
        pygame.draw.circle(surf, (40, 30, 80), (805, 105), 50)  # crescent
        hills(surf, (40, 35, 70), GROUND_Y - 70, 35, 3)
        hills(surf, (25, 30, 50), GROUND_Y - 20, 25, 4)
    else:
        gradient(surf, (95, 170, 240), (190, 225, 250), 0, GROUND_Y)
        pygame.draw.circle(surf, (255, 240, 170), (800, 110), 60)
        pygame.draw.circle(surf, (255, 225, 120), (800, 110), 48)
        for cx, cy, s in ((180, 120, 1.0), (520, 80, 0.8), (680, 220, 0.6)):
            for dx, dy, r in ((0, 0, 36), (40, -12, 44), (85, 0, 34), (42, 12, 38)):
                pygame.draw.circle(surf, (250, 252, 255), (int(cx + dx * s), int(cy + dy * s)), int(r * s))
        hills(surf, (120, 170, 120), GROUND_Y - 70, 35, 1)
        hills(surf, (80, 145, 85), GROUND_Y - 25, 25, 2)
    # a tree
    trunk = (60, 40, 50) if night else (110, 75, 45)
    leaves = [(30, 50, 45), (35, 60, 50)] if night else [(55, 125, 60), (70, 150, 70)]
    pygame.draw.rect(surf, trunk, (110, GROUND_Y - 230, 34, 240))
    for (dx, dy, r), col in zip(((-40, -250, 70), (40, -270, 75), (0, -320, 80), (-10, -220, 60)), leaves * 2):
        pygame.draw.circle(surf, col, (127 + dx, GROUND_Y + dy), r)
    pygame.image.save(surf, path)


def make_foreground(path, night=False):
    surf = pygame.Surface((W, H), pygame.SRCALPHA)
    dark, light, dirt = ((20, 45, 30), (30, 65, 40), (35, 28, 30)) if night else ((50, 130, 45), (75, 165, 60), (120, 85, 50))
    rng = random.Random(5)
    # bush on the right
    for dx, dy, r in ((0, 0, 60), (55, -20, 70), (115, 5, 55), (60, 25, 60)):
        pygame.draw.circle(surf, dark, (720 + dx, GROUND_Y + dy - 10), r)
    pygame.draw.rect(surf, dark, (0, GROUND_Y, W, H - GROUND_Y))
    # grass blades along the top edge
    for x in range(-10, W + 10, 9):
        hgt = rng.randint(14, 34)
        lean = rng.randint(-8, 8)
        pygame.draw.polygon(surf, rng.choice((dark, light)), [(x, GROUND_Y + 4), (x + 12, GROUND_Y + 4), (x + 6 + lean, GROUND_Y - hgt)])
    for _ in range(260):
        x, y = rng.randrange(W), rng.randrange(GROUND_Y + 8, H - 70)
        pygame.draw.line(surf, light, (x, y), (x + rng.randint(-3, 3), y - rng.randint(6, 14)), 2)
    pygame.draw.rect(surf, dirt, (0, H - 70, W, 70))
    pygame.image.save(surf, path)


def draw_bird(s, cx, cy, wing, body=(150, 90, 60), wing_col=(110, 60, 40), belly=(235, 210, 170), beak=(250, 180, 40), dead=False):
    """A round cartoon bird facing right. wing: -1 up .. 1 down."""
    pygame.draw.ellipse(s, body, (cx - 22, cy - 14, 40, 28))
    pygame.draw.ellipse(s, belly, (cx - 14, cy - 2, 26, 14))
    pygame.draw.polygon(s, body, [(cx - 20, cy - 4), (cx - 30, cy - 10), (cx - 30, cy + 4)])  # tail
    pygame.draw.circle(s, body, (cx + 18, cy - 10), 11)
    pygame.draw.polygon(s, beak, [(cx + 27, cy - 13), (cx + 38, cy - 9), (cx + 27, cy - 6)])
    if dead:
        pygame.draw.line(s, (0, 0, 0), (cx + 18, cy - 15), (cx + 24, cy - 9), 2)  # X eye
        pygame.draw.line(s, (0, 0, 0), (cx + 24, cy - 15), (cx + 18, cy - 9), 2)
    else:
        pygame.draw.circle(s, (255, 255, 255), (cx + 21, cy - 12), 4)
        pygame.draw.circle(s, (0, 0, 0), (cx + 22, cy - 12), 2)
    tip_y = cy - 4 + wing * 22
    pygame.draw.polygon(s, wing_col, [(cx - 10, cy - 4), (cx + 8, cy - 4), (cx - 6, tip_y)])


def draw_bat(s, cx, cy, wing, dead=False):
    body, wing_col, eye = (175, 130, 205), (135, 95, 175), (255, 230, 90)
    tip = wing * 20
    for side in (-1, 1):
        pts = [(cx, cy - 4), (cx + side * 30, cy - 4 + tip), (cx + side * 22, cy + 4 + tip * 0.6),
               (cx + side * 14, cy + 1 + tip * 0.4), (cx + side * 8, cy + 6)]
        pygame.draw.polygon(s, wing_col, pts)
    pygame.draw.ellipse(s, body, (cx - 9, cy - 10, 18, 24))
    pygame.draw.polygon(s, body, [(cx - 8, cy - 8), (cx - 6, cy - 18), (cx - 2, cy - 9)])
    pygame.draw.polygon(s, body, [(cx + 8, cy - 8), (cx + 6, cy - 18), (cx + 2, cy - 9)])
    if dead:
        for ex in (-4, 4):
            pygame.draw.line(s, eye, (cx + ex - 2, cy - 5), (cx + ex + 2, cy - 1), 2)
            pygame.draw.line(s, eye, (cx + ex + 2, cy - 5), (cx + ex - 2, cy - 1), 2)
    else:
        pygame.draw.circle(s, eye, (cx - 4, cy - 3), 2)
        pygame.draw.circle(s, eye, (cx + 4, cy - 3), 2)


def make_target_sheet(path, kind):
    """Frames 0-2 fly, 3 hit, 4-5 fall, 6-7 escape. 64x64 each."""
    fw = 64
    sheet = pygame.Surface((fw * 8, fw), pygame.SRCALPHA)
    draw = draw_bird if kind == "bird" else draw_bat
    for i, wing in enumerate((-1, 0, 1)):
        f = pygame.Surface((fw, fw), pygame.SRCALPHA)
        draw(f, 30, 34, wing)
        sheet.blit(f, (i * fw, 0))
    f = pygame.Surface((fw, fw), pygame.SRCALPHA)  # hit: wings flung up, surprised
    draw(f, 30, 34, -1.3, dead=True)
    pygame.draw.circle(f, (255, 255, 255), (52, 10), 6, 2)
    sheet.blit(f, (3 * fw, 0))
    for i, angle in enumerate((90, 110)):  # falling, nose down
        f = pygame.Surface((fw, fw), pygame.SRCALPHA)
        draw(f, 30, 34, 0.6 if i else -0.6, dead=True)
        f = pygame.transform.rotate(f, -angle)
        g = pygame.Surface((fw, fw), pygame.SRCALPHA)
        g.blit(f, f.get_rect(center=(fw // 2, fw // 2)))
        sheet.blit(g, ((4 + i) * fw, 0))
    for i, wing in enumerate((-1, 1)):  # escaping: tilted upward
        f = pygame.Surface((fw, fw), pygame.SRCALPHA)
        draw(f, 30, 34, wing)
        f = pygame.transform.rotate(f, 35)
        g = pygame.Surface((fw, fw), pygame.SRCALPHA)
        g.blit(f, f.get_rect(center=(fw // 2, fw // 2)))
        sheet.blit(g, ((6 + i) * fw, 0))
    pygame.image.save(sheet, path)


def make_dog_sheet(path, kind, fur=(205, 160, 100), ear=(130, 85, 50)):
    """Frames 0-3 walk, 4-5 sniff, 6 jump, 7 hold_one, 8 hold_two, 9-10 laugh. 96x96 each."""
    fw = 96
    sheet = pygame.Surface((fw * 11, fw), pygame.SRCALPHA)
    nose, dark = (40, 30, 30), (60, 40, 30)
    mini = draw_bird if kind == "bird" else draw_bat

    def side_dog(f, legs, head_down=0, jump=False):
        by = 52
        pygame.draw.ellipse(f, fur, (14, by - 14, 52, 30))  # body
        pygame.draw.line(f, fur, (16, by - 4), (4, by - 18 + (6 if jump else 0)), 6)  # tail
        for lx, off in zip((22, 32, 50, 60), legs):
            end = (lx + (10 if jump else off), by + 34 - (10 if jump else abs(off) // 2))
            pygame.draw.line(f, fur, (lx, by + 8), end, 7)
        hx, hy = 70, by - 18 + head_down
        pygame.draw.circle(f, fur, (hx, hy), 15)
        pygame.draw.ellipse(f, fur, (hx + 4, hy - 2, 22, 14))
        pygame.draw.circle(f, nose, (hx + 25, hy + 3), 4)
        pygame.draw.ellipse(f, ear, (hx - 12, hy - 8, 12, 24))
        pygame.draw.circle(f, (0, 0, 0), (hx + 6, hy - 5), 3)

    def front_dog(f, laugh=False, hold=0, bob=0):
        cx, top = 48, 14 + bob
        pygame.draw.ellipse(f, fur, (cx - 22, top + 30, 44, 60))  # torso
        pygame.draw.circle(f, fur, (cx, top + 20), 20)  # head
        pygame.draw.ellipse(f, ear, (cx - 28, top + 8, 12, 28))
        pygame.draw.ellipse(f, ear, (cx + 16, top + 8, 12, 28))
        pygame.draw.ellipse(f, (240, 215, 175), (cx - 10, top + 22, 20, 14))  # muzzle
        pygame.draw.circle(f, nose, (cx, top + 25), 4)
        if laugh:
            for ex in (-8, 8):
                pygame.draw.arc(f, (0, 0, 0), (cx + ex - 5, top + 10, 10, 8), 0, math.pi, 2)
            pygame.draw.ellipse(f, (150, 30, 40), (cx - 7, top + 31, 14, 10))
        else:
            for ex in (-8, 8):
                pygame.draw.circle(f, (0, 0, 0), (cx + ex, top + 14), 3)
            pygame.draw.arc(f, dark, (cx - 7, top + 26, 14, 10), math.pi, 2 * math.pi, 2)
        if hold:
            for i in range(hold):
                side = 1 if i == 0 else -1
                hx = cx + side * 30
                pygame.draw.line(f, fur, (cx + side * 16, top + 44), (hx, top + 4), 8)
                g = pygame.Surface((64, 64), pygame.SRCALPHA)
                mini(g, 30, 34, 0.8, dead=True)
                g = pygame.transform.rotate(pygame.transform.scale(g, (36, 36)), 90)
                f.blit(g, g.get_rect(center=(hx, top + 2)))

    frames = []
    for legs in ((6, -6, -6, 6), (0, 0, 0, 0), (-6, 6, 6, -6), (0, 0, 0, 0)):
        f = pygame.Surface((fw, fw), pygame.SRCALPHA)
        side_dog(f, legs)
        frames.append(f)
    for d in (10, 13):
        f = pygame.Surface((fw, fw), pygame.SRCALPHA)
        side_dog(f, (0, 0, 0, 0), head_down=d)
        frames.append(f)
    f = pygame.Surface((fw, fw), pygame.SRCALPHA)
    side_dog(f, (0, 0, 0, 0), jump=True)
    frames.append(f)
    for hold in (1, 2):
        f = pygame.Surface((fw, fw), pygame.SRCALPHA)
        front_dog(f, hold=hold)
        frames.append(f)
    for bob in (0, 4):
        f = pygame.Surface((fw, fw), pygame.SRCALPHA)
        front_dog(f, laugh=True, bob=bob)
        frames.append(f)
    for i, f in enumerate(frames):
        sheet.blit(f, (i * fw, 0))
    pygame.image.save(sheet, path)


def build_default():
    folder = os.path.join(THEMES, "default")
    os.makedirs(folder, exist_ok=True)
    make_background(os.path.join(folder, "background.png"))
    make_foreground(os.path.join(folder, "foreground.png"))
    make_target_sheet(os.path.join(folder, "target.png"), "bird")
    make_dog_sheet(os.path.join(folder, "dog.png"), "bird")
    default_sounds(folder)
    theme = {
        "name": "Meadow",
        "background": "background.png",
        "foreground": "foreground.png",
        "ground_y": GROUND_Y,
        "sky_color": [95, 170, 240],
        "hud_color": [255, 255, 255],
        "hud_accent": [255, 210, 60],
        "escape_tint": [255, 160, 170, 70],
        "target": {
            "sheet": "target.png", "frame_w": 64, "frame_h": 64, "scale": 1.3, "fps": 10,
            "animations": {"fly": [0, 1, 2, 1], "hit": [3], "fall": [4, 5], "escape": [6, 7]},
        },
        "dog": {
            "sheet": "dog.png", "frame_w": 96, "frame_h": 96, "scale": 1.6, "fps": 8,
            "animations": {"walk": [0, 1, 2, 3], "sniff": [4, 5], "jump": [6],
                           "hold_one": [7], "hold_two": [8], "laugh": [9, 10]},
        },
        "sounds": {k: f"sounds/{k}.wav" for k in (
            "shot", "hit", "fall", "land", "flyaway", "spawn", "round_start", "round_clear",
            "perfect", "game_over", "dog_happy", "laugh", "bark", "sniff")},
    }
    with open(os.path.join(folder, "theme.json"), "w", encoding="utf-8") as f:
        json.dump(theme, f, indent=2)


def build_night():
    """Shows how a theme can extend another: anything not listed here comes from 'default'."""
    folder = os.path.join(THEMES, "night")
    os.makedirs(folder, exist_ok=True)
    make_background(os.path.join(folder, "background.png"), night=True)
    make_foreground(os.path.join(folder, "foreground.png"), night=True)
    make_target_sheet(os.path.join(folder, "target.png"), "bat")
    make_dog_sheet(os.path.join(folder, "dog.png"), "bat", fur=(150, 150, 165), ear=(80, 80, 95))
    night_sounds(folder)
    theme = {
        "name": "Night Bats",
        "extends": "default",
        "background": "background.png",
        "foreground": "foreground.png",
        "hud_accent": [180, 140, 255],
        "escape_tint": [120, 40, 160, 70],
        "target": {"sheet": "target.png", "scale": 1.5},
        "dog": {"sheet": "dog.png"},
        "sounds": {"shot": "sounds/shot.wav", "spawn": "sounds/spawn.wav", "round_start": "sounds/round_start.wav"},
    }
    with open(os.path.join(folder, "theme.json"), "w", encoding="utf-8") as f:
        json.dump(theme, f, indent=2)


if __name__ == "__main__":
    pygame.init()
    build_default()
    build_night()
    print("Wrote themes/default and themes/night")
