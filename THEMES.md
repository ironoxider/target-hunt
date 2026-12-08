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
| `name` | Shown on the menu |
| `extends` | Another theme folder to borrow from |
| `background` | Image behind everything. Scaled to the screen (960×720 by default). |
| `foreground` | Image in front of the targets and dog, usually grass. **Must be transparent above the ground line.** The dog hides behind it. |
| `ground_y` | Pixel row where the grass begins. Targets rise from and fall into this line; the dog pops up from it. |
| `sky_color` | Fill colour used if there's no background image |
| `hud_color`, `hud_accent` | Text and highlight colours, `[r, g, b]` |
| `escape_tint` | Colour wash while targets fly away, `[r, g, b, alpha]`, or leave it out |
| `font` | Optional `.ttf` file for all text |
| `crosshair` | Optional image to replace the drawn crosshair |
| `target` | Sprite sheet for the targets (see below) |
| `dog` | Sprite sheet for the dog (see below) |
| `sounds` | Map of sound name to file. A list of files picks one at random each time. |

## Sprite sheets

A sheet is one image cut into equal frames, read left to right then top to bottom, numbered
from 0. `frame_w` and `frame_h` give the frame size, `scale` resizes them, `fps` sets the
animation speed, and `animations` lists which frame numbers make up each animation.

Draw everything **facing right**; the game flips frames when moving left. Use PNG with a
transparent background.

**Target animations:** `fly` (needed), `hit` (the frozen moment after being shot), `fall`,
`escape` (flying away; falls back to `fly`).

**Dog animations:** `walk`, `sniff`, `jump`, `hold_one` (holding up one target),
`hold_two` (two), `laugh`. Only the top part of the pop-up frames shows above the grass, so
put the head and raised arms at the top of the frame.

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
| `sniff`, `bark` | Dog intro |
| `dog_happy`, `laugh` | Dog pops up with a catch, or with nothing |

## Tips

- Free tools: Piskel or Aseprite for pixel-art sprite sheets, GIMP or Krita for backgrounds,
  Audacity for recording and trimming sounds, jsfxr for retro sound effects.
- Keep the background and foreground at the screen size so nothing is stretched.
- `python tools/make_themes.py` shows how the placeholder art is built, and rebuilds the
  `default` and `night` themes if you break them. It never touches other theme folders.
