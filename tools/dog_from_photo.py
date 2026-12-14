"""Turn a photo of a real dog into a pixel-art dog for the game.

    .venv/bin/python tools/dog_from_photo.py photo.jpg            (Linux, Mac, Raspberry Pi)
    .venv\\Scripts\\python tools\\dog_from_photo.py photo.jpg       (Windows)
    or drag a photo onto Make-Dog.bat (Windows)

It writes a new theme, themes/private-mydog, with the dog's walking, sniffing, jumping,
holding and laughing frames, then you play it with:   play.sh --theme private-mydog

Best results:
- A side view of the dog, facing right (or add --flip), with the whole dog in the picture.
- A plain background (a wall, a floor, grass). Even better, cut the dog out first so the
  background is transparent: on an iPhone or iPad press and hold the dog in Photos and
  choose Copy or Share; on Android use "cutout" in the Gallery or Photos editor; on Windows
  use "Remove background" in Photos or Paint; on a Mac use Preview's Remove Background.
  Save the cut-out as a PNG.
- Extra photos are optional: --laugh (mouth open), --happy (for holding the catch),
  --jump. Anything you leave out is made from the main photo.

Folders whose names start with "private-" are left out of git, so family photos stay private.
"""
import argparse
import json
import os
import random
import sys

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")
os.environ.setdefault("PYGAME_HIDE_SUPPORT_PROMPT", "1")

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

import pygame  # noqa: E402

THEMES_DIR = os.path.join(ROOT, "themes")


# -- cutting the dog out of the photo -----------------------------------------
def load_photo(path, work=200):
    """The photo shrunk to about `work` pixels across, with an alpha channel."""
    img = pygame.image.load(path)
    img = img.convert_alpha() if pygame.display.get_surface() else img.convert_alpha()
    w, h = img.get_size()
    k = work / max(w, h)
    if k < 1:
        img = pygame.transform.smoothscale(img, (max(1, round(w * k)), max(1, round(h * k))))
    return img


def has_transparency(img):
    w, h = img.get_size()
    step = max(1, min(w, h) // 50)
    return any(img.get_at((x, y)).a < 200 for x in range(0, w, step) for y in range(0, h, step))


def remove_background(img, tolerance):
    """Make the background transparent by flooding in from the edges of the picture.

    Works on fairly plain backgrounds. Pixels count as background while they stay close in
    colour to their neighbour and to the colours seen round the edge.
    """
    w, h = img.get_size()
    px = [[tuple(img.get_at((x, y)))[:3] for y in range(h)] for x in range(w)]
    edge = [px[x][y] for x in range(w) for y in (0, h - 1)] + [px[x][y] for y in range(h) for x in (0, w - 1)]
    # Typical edge colours, taken all the way round (so a two-tone background, like a wall
    # and a floor, still works).
    seeds = edge[:: max(1, len(edge) // 64)]

    def dist(a, b):
        return abs(a[0] - b[0]) + abs(a[1] - b[1]) + abs(a[2] - b[2])

    def near_edge_colour(c):
        return min(dist(c, s) for s in seeds) <= tolerance * 1.5

    bg = [[False] * h for _ in range(w)]
    stack = [(x, y) for x in range(w) for y in (0, h - 1)] + [(x, y) for y in range(h) for x in (0, w - 1)]
    for x, y in stack:
        bg[x][y] = True
    while stack:
        x, y = stack.pop()
        c = px[x][y]
        for nx, ny in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)):
            if 0 <= nx < w and 0 <= ny < h and not bg[nx][ny]:
                n = px[nx][ny]
                if dist(c, n) <= tolerance and near_edge_colour(n):
                    bg[nx][ny] = True
                    stack.append((nx, ny))
    out = img.copy()
    for x in range(w):
        for y in range(h):
            if bg[x][y]:
                out.set_at((x, y), (0, 0, 0, 0))
    return out


def keep_biggest_blob(img):
    """Drop specks of leftover background: keep only the largest solid shape."""
    w, h = img.get_size()
    solid = [[img.get_at((x, y)).a >= 128 for y in range(h)] for x in range(w)]
    seen = [[False] * h for _ in range(w)]
    best = []
    for sx in range(w):
        for sy in range(h):
            if solid[sx][sy] and not seen[sx][sy]:
                blob, stack = [], [(sx, sy)]
                seen[sx][sy] = True
                while stack:
                    x, y = stack.pop()
                    blob.append((x, y))
                    for nx, ny in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)):
                        if 0 <= nx < w and 0 <= ny < h and solid[nx][ny] and not seen[nx][ny]:
                            seen[nx][ny] = True
                            stack.append((nx, ny))
                if len(blob) > len(best):
                    best = blob
    out = pygame.Surface((w, h), pygame.SRCALPHA)
    for x, y in best:
        out.set_at((x, y), img.get_at((x, y)))
    return out


def crop_to_subject(img):
    rect = img.get_bounding_rect(min_alpha=128)
    if rect.width == 0:
        raise SystemExit("Could not find the dog in the photo. Try a cut-out PNG or a different --tolerance.")
    return img.subsurface(rect).copy()


# -- pixel art ------------------------------------------------------------------
def pixelate(img, grid, colours):
    """Shrink to a small grid of chunky pixels with a limited set of colours."""
    w, h = img.get_size()
    k = (grid - 2) / max(w, h)  # leave room for the outline
    small = pygame.transform.smoothscale(img, (max(1, round(w * k)), max(1, round(h * k))))
    sw, sh = small.get_size()
    pts = [(x, y) for x in range(sw) for y in range(sh) if small.get_at((x, y)).a >= 128]
    cols = [tuple(small.get_at(p))[:3] for p in pts]
    palette = kmeans(cols, colours)
    out = pygame.Surface((sw, sh), pygame.SRCALPHA)
    for p, c in zip(pts, cols):
        out.set_at(p, nearest(palette, c) + (255,))
    return add_outline(out, palette)


def kmeans(cols, k, rounds=12):
    random.seed(2)
    uniq = list(set(cols))
    centres = random.sample(uniq, min(k, len(uniq)))
    for _ in range(rounds):
        groups = [[] for _ in centres]
        for c in cols:
            groups[min(range(len(centres)), key=lambda i: sq(c, centres[i]))].append(c)
        centres = [tuple(sum(ch) // len(g) for ch in zip(*g)) if g else centres[i] for i, g in enumerate(groups)]
    return centres


def sq(a, b):
    return (a[0] - b[0]) ** 2 + (a[1] - b[1]) ** 2 + (a[2] - b[2]) ** 2


def nearest(palette, c):
    return min(palette, key=lambda p: sq(p, c))


def add_outline(img, palette):
    w, h = img.get_size()
    darkest = min(palette, key=sum)
    line = tuple(max(0, v // 3) for v in darkest) + (255,)
    out = pygame.Surface((w + 2, h + 2), pygame.SRCALPHA)
    out.blit(img, (1, 1))
    solid = {(x + 1, y + 1) for x in range(w) for y in range(h) if img.get_at((x, y)).a}
    for x, y in list(solid):
        for nx, ny in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)):
            if (nx, ny) not in solid:
                out.set_at((nx, ny), line)
    return out


def to_frame(sprite, grid, size, dy=0, wiggle=0):
    """Place a pixel sprite feet-down in a square frame, then blow it up with sharp pixels.

    dy lifts it (for bobbing); wiggle shifts the bottom third sideways (moving legs).
    """
    canvas = pygame.Surface((grid, grid), pygame.SRCALPHA)
    sw, sh = sprite.get_size()
    x = (grid - sw) // 2
    y = grid - sh - dy
    if wiggle:
        cut = sh * 2 // 3
        canvas.blit(sprite, (x, y), pygame.Rect(0, 0, sw, cut))
        canvas.blit(sprite, (x + wiggle, y + cut), pygame.Rect(0, cut, sw, sh - cut))
    else:
        canvas.blit(sprite, (x, y))
    return pygame.transform.scale(canvas, (size, size))


def tilt(sprite, degrees):
    """Rotate a pixel sprite, keeping hard pixel edges."""
    return pygame.transform.rotate(sprite, degrees)


def with_catch(frame, bird, count):
    """Hold up one or two of the theme's shot targets, resting on top of the dog."""
    fw, fh = frame.get_size()
    body = pygame.transform.scale(frame, (fw * 4 // 5, fh * 4 // 5))
    out = pygame.Surface((fw, fh), pygame.SRCALPHA)
    bx = (fw - body.get_width()) // 2
    out.blit(body, (bx, fh - body.get_height()))
    top = out.get_bounding_rect(min_alpha=128).top
    bw = fw * 2 // 5
    b = pygame.transform.scale(bird, (bw, round(bird.get_height() * bw / bird.get_width())))
    y = max(0, top - b.get_height() * 3 // 4)
    xs = [fw // 2 - bw // 2] if count == 1 else [fw // 2 - bw + bw // 8, fw // 2 - bw // 8]
    for x in xs:
        out.blit(b, (x, y))
    return out


# -- putting it together ------------------------------------------------------------
def build(args):
    pygame.init()
    pygame.display.set_mode((1, 1))
    from theme import Theme

    def sprite_from(path):
        img = load_photo(path)
        if not has_transparency(img):
            img = remove_background(img, args.tolerance)
        img = crop_to_subject(keep_biggest_blob(img))
        if args.flip:
            img = pygame.transform.flip(img, True, False)
        return pixelate(img, args.pixels, args.colours)

    main = sprite_from(args.photo)
    laugh = sprite_from(args.laugh) if args.laugh else main
    happy = sprite_from(args.happy) if args.happy else main
    jump = sprite_from(args.jump) if args.jump else tilt(main, 14)
    g, s = args.pixels, args.size

    base = Theme(args.base, (960, 720))
    bird = base.target.frame("hit", 0, fallback="fly")

    frames = {
        "walk": [to_frame(main, g, s, 0, 1), to_frame(main, g, s, 1), to_frame(main, g, s, 0, -1), to_frame(main, g, s, 1)],
        "sniff": [to_frame(tilt(main, -6), g, s), to_frame(tilt(main, -9), g, s)],
        "jump": [to_frame(jump, g, s)],
        "hold_one": [with_catch(to_frame(happy, g, s), bird, 1)],
        "hold_two": [with_catch(to_frame(happy, g, s), bird, 2)],
        "laugh": [to_frame(laugh, g, s, 0), to_frame(laugh, g, s, 2)],
    }

    folder = os.path.join(THEMES_DIR, args.name)
    os.makedirs(os.path.join(folder, "dog"), exist_ok=True)
    spec = {}
    for anim, imgs in frames.items():
        spec[anim] = []
        for i, img in enumerate(imgs):
            rel = f"dog/{anim}{i + 1}.png"
            pygame.image.save(img, os.path.join(folder, rel))
            spec[anim].append(rel)

    theme_path = os.path.join(folder, "theme.json")
    data = {}
    if os.path.exists(theme_path):  # keep any other changes made to this theme by hand
        with open(theme_path, encoding="utf-8") as f:
            data = json.load(f)
    data.setdefault("name", args.title)
    data["extends"] = args.base
    data["dog"] = {"frames": spec, "fps": 8, "scale": 1.0}

    if args.popup:
        popup = pygame.transform.scale(to_frame(laugh, g, g), (192, 192))
        os.makedirs(os.path.join(folder, "popups"), exist_ok=True)
        pygame.image.save(popup, os.path.join(folder, "popups", "dog.png"))
        popups = base.data.get("popups", [])
        data["popups"] = [dict(p, image="popups/dog.png") for p in popups] or [
            {"name": "dog", "image": "popups/dog.png", "corner": "bottom_right", "duration": 0.9,
             "events": ["hit"], "chance": 0.05, "cooldown": 20}]

    with open(theme_path, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2)

    # A preview strip of every frame, to check the result at a glance.
    strip = [img for imgs in frames.values() for img in imgs]
    preview = pygame.Surface((s * len(strip), s), pygame.SRCALPHA)
    preview.fill((95, 170, 240))
    for i, img in enumerate(strip):
        preview.blit(img, (i * s, 0))
    pygame.image.save(preview, os.path.join(folder, "preview.png"))
    return folder


def main():
    p = argparse.ArgumentParser(description="Make a pixel-art game dog from a photo of your dog.")
    p.add_argument("photo", help="photo of the dog, side view (JPG or PNG; a cut-out PNG works best)")
    p.add_argument("--laugh", help="optional photo for the laughing pop-up (mouth open)")
    p.add_argument("--happy", help="optional photo for holding up the catch")
    p.add_argument("--jump", help="optional photo for the jump into the grass")
    p.add_argument("--name", default="private-mydog", help="theme folder to write (default private-mydog)")
    p.add_argument("--title", default="My Dog", help="theme name shown in the game")
    p.add_argument("--base", default="default", help="theme to build on: default or night")
    p.add_argument("--flip", action="store_true", help="mirror the photo (use if the dog faces left)")
    p.add_argument("--pixels", type=int, default=48, help="how many chunky pixels across (default 48; fewer = blockier)")
    p.add_argument("--colours", "--colors", type=int, default=12, help="number of colours (default 12)")
    p.add_argument("--size", type=int, default=144, help="frame size on screen in pixels (default 144)")
    p.add_argument("--tolerance", type=int, default=30,
                   help="background removal: higher removes more (default 30); ignored for cut-out PNGs")
    p.add_argument("--popup", action="store_true", help="also use the pixel dog as the surprise pop-up picture")
    args = p.parse_args()
    for photo in (args.photo, args.laugh, args.happy, args.jump):
        if photo and not os.path.isfile(photo):
            raise SystemExit(f"Can't find the photo {photo}")
    if not args.name.startswith("private-"):
        print("Note: theme folders that don't start with 'private-' are included if you push to git.")
    folder = build(args)
    rel = os.path.relpath(folder, ROOT)
    print(f"Made {rel}. Check {os.path.join(rel, 'preview.png')}, then play it with:  --theme {args.name}")


if __name__ == "__main__":
    main()
