# Making a theme

A theme is a folder in `themes/` containing a `theme.json` and the files it names. The game
finds new themes automatically; cycle to them with **T** on the menu or use `--theme <folder>`.

## Start small with `extends`

```json
{
  "name": "Space Rocks",
  "extends": "default",
  "target": { "sheet": "rock.png", "frame_w": 64, "frame_h": 64,
              "animations": { "fly": [0, 1, 2, 3], "hit": [4], "fall": [5, 6] } }
}
```

Anything you leave out (and any file not found in your folder) comes from the theme you
extend. Settings merge key by key, so in `themes/night/theme.json`, `"target": {"sheet": "target.png", "scale": 1.5}`
keeps default's frame sizes and animations.

## All keys

| Key | Meaning |
|---|---|
| `name` | Theme name, shown on the menu's theme button |
| `title` | Big title at the top of the menu (default `TARGET HUNT`) |
| `logo`, `logo_size` | Optional picture shown either side of the menu title, and its width in pixels (default 110) |
| `extends` | Another theme folder to borrow from |
| `background` | Image behind everything. Scaled to the screen (960×720 by default). |
| `foreground` | Image in front of the targets and dog, usually grass. **Must be transparent above the ground line.** The dog hides behind it. |
| `ground_y` | Pixel row where the grass begins. Targets rise from and fall into this line; the dog pops up from it. |
| `sky_color` | Fill colour used if there's no background image |
| `hud_color`, `hud_accent` | Text and highlight colours, `[r, g, b]` |
| `player2_color` | Colour of player 2's marker and score in Shooter vs Flyer |
| `escape_tint` | Colour wash while targets fly away, `[r, g, b, alpha]`, or leave it out |
| `font` | Optional `.ttf` file for all text |
| `crosshair` | Optional image to replace the drawn crosshair |
| `target` | Sprite sheet for the targets (see below) |
| `dog` | Sprite sheet for the dog (see below) |
| `sounds` | Map of sound name to file. A list of files picks one at random each time. |
| `bonus_round` | Optional special round with its own targets (see below) |

## Sprite sheets

There are two ways to supply animation frames: one **sprite sheet** image, or **separate picture
files** (below). A sheet is one image cut into equal frames, read left to right then top to bottom, numbered
from 0. `frame_w` and `frame_h` give the frame size, `scale` resizes them, `fps` sets the
animation speed, and `animations` lists which frame numbers make up each animation.

Draw everything **facing right**; the game flips frames when moving left. Use PNG with a
transparent background.

**Target animations:** `fly` (needed), `hit` (the frozen moment after being shot), `fall`,
`escape` (flying away; falls back to `fly`).

**Dog animations:** `walk`, `sniff`, `jump`, `hold_one` (holding up one target),
`hold_two` (two), `laugh`. Only the top part of the pop-up frames shows above the grass, so
put the head and raised arms at the top of the frame.

### Separate picture files (no sprite sheet)

Instead of one sheet, you can give one picture file per frame with `frames`:

```json
"target": { "frames": ["bird1.png", "bird2.png"], "fps": 8 }
```

A plain list is the flying animation (for the dog, the walking one). To set other animations
too, name them:

```json
"target": {
  "frames": {
    "fly":  ["bird1.png", "bird2.png", "bird3.png", "bird2.png"],
    "hit":  ["bird_hit.png"],
    "fall": ["bird_fall.png"]
  },
  "fps": 8,
  "scale": 1.5
}
```

- All frames are resized to match the first one, so draw them the same size.
- Animations you leave out use the flying frames (the dog's walking frames).
- `frames` replaces the sprite sheet of the theme you `extend` completely, including its
  `scale` (which starts again at 1.0), so the two are never mixed.

## Sounds

`.wav` and `.ogg` both work. Any name can be left out and the game stays silent at that moment.

| Name | Plays when |
|---|---|
| `shot` | Trigger pulled |
| `spawn` | Targets appear |
| `hit` | A target is hit |
| `fall`, `land` | It falls, and hits the ground |
| `flyaway` | Remaining targets escape |
| `round_start`, `round_clear`, `perfect`, `game_over` | Round events |
| `bonus_round` | Start of a bonus round (plays after `round_start`) |
| `sniff`, `bark` | Dog intro |
| `reload`, `empty` | Reloading starts, and the trigger is pulled with no ammo |
| `dog_happy`, `laugh` | Dog pops up with a catch, or with nothing |

## Pop-ups (the "Toasty" effect)

A pop-up is a picture that slides in from a corner, with a sound, when something happens in
the game. List as many as you like under `popups`:

```json
"popups": [
  { "name": "toasty", "image": "popups/toasty.png", "sound": "sounds/toasty.wav",
    "corner": "bottom_right", "duration": 0.9,
    "events": ["hit"], "chance": 0.05, "cooldown": 20 }
]
```

| Key | Meaning |
|---|---|
| `name` | Any label |
| `image` | PNG with a transparent background. It shows at its own size; use `scale` to resize it. Leave it out for a sound-only pop-up. |
| `sound` | `.wav` or `.ogg` to play. Leave it out for a silent pop-up. |
| `corner` | `bottom_right`, `bottom_left`, `top_right`, `top_left`, or `center` (grows from the middle) |
| `duration` | Seconds it stays fully in view |
| `volume` | 0.0 to 1.0 |
| `events` | Which moments can trigger it (list below) |
| `chance` | 0.05 = a 1 in 20 chance each time. Use 1.0 while testing. |
| `cooldown` | Seconds before it can appear again |

Events: `hit` (each target hit), `double_hit` (every target in a wave hit), `miss` (a wave
with no hits), `dog_laugh`, `perfect_round`, `round_start`, `bonus_round`, `game_over`.

**Tip:** a photo of a person cut out with a transparent background, plus a short recording
of them saying a catchphrase, makes the best pop-up. Get their permission first.

## Secrets

Secrets are hidden actions. Each one can show a picture, play a sound, and open a web page
(after the picture has gone). The game minimises itself and pauses when a page opens;
shooting or pressing a key carries on.

```json
"sky_object_rect": [736, 46, 128, 128],
"secrets": [
  { "name": "shoot the laughing dog", "trigger": "shoot_dog", "only_when_laughing": true,
    "image": "popups/gotcha.png", "sound": "sounds/gotcha.wav", "corner": "center",
    "duration": 1.3, "url": "https://www.youtube.com/watch?v=dQw4w9WgXcQ" },
  { "name": "shoot the sun 3 times", "trigger": "shoot_area", "area": "sky_object", "shots": 3, "...": "..." },
  { "name": "key code", "trigger": "key_code",
    "keys": ["up", "up", "down", "down", "left", "right", "left", "right", "b", "a"], "...": "..." }
]
```

| Trigger | Extra keys | Fires when |
|---|---|---|
| `shoot_dog` | `only_when_laughing` (default `true`) | The visible part of the dog is shot |
| `shoot_area` | `area`: `[x, y, width, height]`, or `"sky_object"` to use the theme's `sky_object_rect`; `shots` (default 3) | That many shots in a row land inside the area. A shot elsewhere resets the count. |
| `key_code` | `keys`: key names as pygame calls them (`up`, `a`, `space`, `return`, `1`...) | The keys are typed in order, on any screen except calibration |

A secret also takes all the pop-up keys (`image`, `sound`, `corner`, `duration`, `scale`,
`volume`), plus `url` for a page to open. Every part is optional: a secret could just play a
sound, or just open a link.

Because `sky_object_rect` is a separate key, a theme that `extends` another can move the
sun/moon target without copying the whole `secrets` list (the night theme does this for its
moon). Note that a list such as `secrets` or `popups` is replaced as a whole, not merged, when
a theme sets its own.

To turn pop-ups or secrets off without editing themes (for example in class), set
`"popups_enabled": false` or `"secrets_enabled": false` in `settings.json`.

**Copyright:** the GitHub repository is public. Linking to a video is fine, but don't commit
songs, clips or pictures you don't have the rights to. For personal-only files, keep them in
a theme folder named with a `private-` prefix (for example `themes/private-mine/`); `.gitignore`
keeps those folders off GitHub.

## Bonus round

Every few rounds, a bonus round can swap in different targets worth more points, with a
picture faintly in the sky and its own title:

```json
"bonus_round": {
  "every": 3,
  "title": "SPIRIT ROUND!",
  "points_multiplier": 2,
  "target": { "sheet": "bonus_target.png", "frame_w": 64, "frame_h": 64, "scale": 1.3,
              "animations": { "fly": [0, 1, 2, 1], "hit": [3], "fall": [4, 5], "escape": [6, 7] } },
  "image": "logo.png", "image_size": 300, "image_alpha": 90
}
```

| Key | Meaning |
|---|---|
| `every` | Rounds 3, 6, 9… are bonus rounds when this is 3 |
| `title` | Shown under the round number (default `BONUS ROUND!`) |
| `points_multiplier` | Points per hit are multiplied by this (default 2) |
| `target` | Targets for the bonus round, as a sprite sheet or `frames` like the normal `target`. Leave it out to keep the normal targets. |
| `image`, `image_size`, `image_alpha` | Optional picture drawn in the sky during the round, its width, and how see-through it is (0–255, default 110) |

Leave `bonus_round` out of a theme for no bonus rounds. A `bonus_round` sound and pop-up
event let you add a fanfare.

## Your own dog from a photo

`tools/dog_from_photo.py` turns a photo of a real dog into a pixel-art dog with every animation
the game needs, in a new theme called `private-mydog`:

- **Windows:** drag the photo onto `Make-Dog.bat`.
- **Linux, Mac, Raspberry Pi:** in the game folder, run
  `.venv/bin/python tools/dog_from_photo.py photo.jpg --popup`, then `./play.sh --theme private-mydog`.

Run the game once first so its Python environment exists. Then look at
`themes/private-mydog/preview.png` to see every frame.

For the best result:

- Use a **side view** of the whole dog. The dog should face right; add `--flip` if it faces left.
- Use a **plain background** (wall, floor, lawn). Better still, cut the dog out first and save
  it as a PNG with a transparent background: iPhone/iPad Photos (press and hold the dog),
  Android Gallery or Photos, Windows Photos or Paint ("Remove background"), or Mac Preview.
- If bits of background are left, raise `--tolerance` (default 30). If bits of the dog
  vanish, lower it, or use a cut-out.
- Add `--laugh mouth-open.jpg` for the laughing pop-up and `--happy proud.jpg` for holding
  up the catch. Anything you leave out is made from the main photo.
- Add `--face closeup.jpg` to use a close-up of the dog's face as the surprise pop-up.
- **Real walking legs from a video:** give a clip of the dog walking past side-on, and the
  seconds to take frames from (half a second is about one stride):
  `--video clip.mp4 --start 3.2 --end 3.7`. The frames used are saved in the theme's
  `video-frames` folder so you can check them. The main photo is then optional. Video needs
  OpenCV, installed once with `.venv/bin/python -m pip install opencv-python`
  (Windows: `.venv\Scripts\python -m pip install opencv-python`).
- Or give 2–6 burst-mode photos in a row with `--walk a.jpg b.jpg c.jpg d.jpg`.
- `--pixels 32` is blockier, `--pixels 64` more detailed; `--colours` sets the number of
  colours (default 12). `--base night` builds on the night theme.
- `--popup` also makes the pixel dog the surprise pop-up picture.
- **Dark dogs:** `--brighten 1.2` lifts dark colours a little so the eyes and markings of a
  black dog still show at pixel size. Much more than 1.3 washes the coat out to grey.
- For the pop-up poses, a head-and-shoulders crop works better than the whole dog, since
  only the top of the dog shows above the grass.

The theme folder starts with `private-`, so the photos stay off GitHub. Running the tool again
replaces the dog frames but keeps any other changes you made to that theme.

## Tips

- Free tools: Piskel or Aseprite for pixel-art sprite sheets, GIMP or Krita for backgrounds,
  Audacity for recording and trimming sounds, jsfxr for retro sound effects.
- Keep the background and foreground at the screen size so nothing is stretched.
- `python tools/make_themes.py` shows how the placeholder art is built, and rebuilds the
  `default` and `night` themes if you break them. It never touches other theme folders.
