# Target Hunt

A light-gun shooting game in pygame with swappable themes. The targets, background, dog and
sound effects are all loaded from a theme folder, so you can reskin the game without touching code.

## Run it

**Easiest: double-click the launcher.**

| System | Double-click | Notes |
|---|---|---|
| Windows | `Play.bat` | If Windows says it "protected your PC", click **More info**, then **Run anyway**. |
| Mac | `Play.command` | The first time, right-click it and choose **Open** (macOS blocks downloaded scripts otherwise). |
| Linux / Chromebook | `play.sh` (or run `./play.sh` in a terminal) | |

The first run takes a minute: it creates a private Python environment in a hidden `.venv` folder
inside the game folder and installs pygame into it. That needs internet once. After that it
starts straight away, offline. Nothing is installed anywhere else on the computer.

The computer needs **Python 3.8 or newer** ([python.org/downloads](https://www.python.org/downloads/)).
On Windows, tick **"Add python.exe to PATH"** in the installer. If setup ever goes wrong, delete
the `.venv` folder and run the launcher again.

**Chromebooks:** turn on Linux in ChromeOS Settings (Developers → Linux development
environment), then move the game folder into **Linux files** in the Files app. Open the
**Terminal** app and run `cd target-hunt` followed by `./play.sh`; double-clicking it in the
Files app doesn't work. On the first run it asks to install one system package
(`python3-venv`). Answer Y, and it carries on to install pygame and start the game.

Command-line options work with the launchers too: `play.sh --theme night`, `--fullscreen`,
`--windowed`, `--no-crosshair`, `--no-reload`, `--list-themes`.

**Manual way:** `pip install -r requirements.txt`, then `python main.py`.

## Make a standalone app (no Python needed to play)

To give the game to computers without Python, build a standalone version. Python is only
needed on the computer that does the building.

1. On a computer of the **same type** you're building for (build on Windows for Windows, on a
   Mac for Macs), double-click `Build-App.bat` (Windows) or `Build-App.command` (Mac), or run
   `python tools/build_app.py`. It takes a few minutes and needs internet.
2. The game is in `dist/TargetHunt/`, and `dist/TargetHunt-<system>.zip` is ready to share.
   Players unzip it and run `TargetHunt.exe` (Windows) or `TargetHunt.app` (Mac).

The `themes/` folder and `settings.json` sit beside the app as normal files, so the built game
can still be reskinned and tuned without rebuilding. Because the app isn't signed, Windows and
macOS show a warning the first time; use the same steps as for the launchers above. On school
computers, IT may need to allow it.

## Controls

| Action | Input |
|---|---|
| Aim | Mouse, or a light gun that acts as a mouse |
| Shoot | Left click, Space, or any gamepad button |
| Reload | Right click, R, Page Up / Page Down, or shoot the very edge of the screen (when reloading is on) |
| Menu | Shoot a button, or 1 / Enter = 1 player, 2 = take turns, 3 = shooter vs flyer, C = calibrate, T = next theme |
| Back / quit | Esc |
| Toggle fullscreen | F11 |

## Pop-ups and secrets (spoilers!)

- Now and then a hit makes a **Toasty** pop-up slide in from the bottom-right corner.
- Three secrets show a "GOTCHA!" sign and then open a surprise video in the web browser:
  - shoot the dog while it's laughing at you
  - shoot the sun (or the moon in the night theme) 3 times in a row
  - type ↑ ↑ ↓ ↓ ← → ← → B A on any screen

  The game minimises and pauses while the page is open; shoot or press a key to carry on.

All the pictures, sounds, chances, triggers and links are set in each theme's `theme.json`
(see THEMES.md). To switch them off, set `"popups_enabled": false` or
`"secrets_enabled": false` in `settings.json`.

## Reloading (can be turned off)

By default you have a **6-shot magazine** that carries over between waves and refills at the
start of each round. Birds only fly away when time runs out, so when you're empty you reload:
right-click, press **R**, or shoot at the very edge of the screen (how most light guns reload).
A reload takes 0.8 seconds and you can't shoot meanwhile. An empty trigger just clicks, and
"RELOAD!" flashes.

**To turn it off** and go back to the classic 3 shots per wave, set `"enabled": false` under
`"reload"` in `settings.json`, or start the game with `--no-reload` (`--reload` forces it on).
The other settings there: `magazine_size`, `reload_time`, and `offscreen_reload` (set it to
`false` if mouse players keep reloading by accident at the screen edge).

In Shooter vs Flyer, R doesn't reload, because the keyboard belongs to player 2; use
right-click or the screen edge.

## Game modes

- **1 Player:** the normal game.
- **2 Players: Take Turns:** players alternate whole rounds, sharing one gun or mouse, each
  with their own round number and score. A player who fails a round is out; the other keeps
  going until they're out too. The higher score wins.
- **2 Players: Shooter vs Flyer:** player 1 shoots with the gun or mouse. In each wave one
  bird is marked **P2**, and player 2 steers it with the arrow keys, WASD, or a gamepad's
  stick or d-pad. The shooter scores for hits as usual; the flyer scores
  `flyer_points_per_escape` (1500) each time their bird gets away. The game ends when the
  shooter fails a round, and the higher score wins. In this mode Space and gamepad buttons
  don't fire, so player 2 can't shoot by accident. Tune the flyer's speed and reward with
  `flyer_speed` and `flyer_points_per_escape` in `settings.json`. Each theme can set the P2
  colour with `player2_color`.

Two people can't shoot at the same time yet: the computer merges every mouse-like device
(light guns, a Wii Remote in DolphinBar mouse mode, touchscreens) into one pointer.

## How a game works

Each round has 5 waves of 2 targets. You get 3 shots per wave. Targets fly away when you run
out of shots or time. Hit enough targets (the marker on the hit tracker) to go to the next
round, which is faster. Hit them all for a perfect-round bonus. Every number here is in
`settings.json` under `gameplay`.

## Project layout

```
Play.bat, Play.command, play.sh       launchers that set up pygame on first run
Build-App.bat, Build-App.command      build a standalone app (runs tools/build_app.py)
main.py          start-up and command-line options
game.py          game states (menu, calibrate, intro, wave, dog reaction, round end), HUD, main loop
extras.py        pop-ups and secret actions
entities.py      Target and Dog behaviour
theme.py         loads theme.json, sprite sheets and sounds
gun_input.py     the input layer and calibration
settings.py      reads settings.json
settings.json    screen size, crosshair, gameplay numbers
themes/          one folder per theme (see THEMES.md)
tools/build_app.py     standalone build with PyInstaller
tools/make_themes.py   draws and synthesizes the placeholder 'default' and 'night' themes
```

## Using a light gun

The game only reads the pointer position and a trigger, so any gun that shows up as a USB
mouse works as-is (GUN4IR, Samco, Sinden, or a Wii Remote through a DolphinBar).

**Wii Remote with a Mayflash DolphinBar:** plug in the DolphinBar, centre it above or below
the screen, and press its MODE button until mode 1 (mouse) is lit. Press the DolphinBar's
SYNC button, then the red SYNC button inside the remote's battery cover. The pointer then
follows the remote, B is the trigger, the D-pad sends arrow keys, and two of the buttons send
Page Up and Page Down, which reload. In mode 1 the nunchuk sends nothing.

**Shaky pointer?** A handheld remote wobbles, so the game steadies small movements while
big, fast moves still go straight to where you point. Change `"aim_smoothing"` in
`settings.json` (0 = off, 0.7 = default, up to 0.9 = steadier but a little slower to follow),
or start with `--smoothing 0.8`.

**What does each button send?** Run `.venv/bin/python tools/button_test.py`
(Windows: `.venv\Scripts\python tools\button_test.py`) and press the buttons one at a time.

1. Run in fullscreen (`--fullscreen`) so the gun's screen edges match the game's.
2. Choose **CALIBRATE** and shoot the five targets. The correction is saved to `calibration.json`.
   Press R on the calibration screen to clear it.
3. Once aiming is accurate, try `--no-crosshair` for the real light-gun feel.

To support a device that doesn't act as a mouse (for example reading a Wii Remote directly,
or a webcam tracking an IR dot), write a subclass of `GunInput` in `gun_input.py` with
`raw_aim()` and `is_trigger(event)`, and use it in `Game.__init__` in place of `PointerGun`.

## Making your own theme

**Use your own dog:** drag a photo of it onto `Make-Dog.bat` (Windows), or run
`.venv/bin/python tools/dog_from_photo.py photo.jpg --popup` (Linux, Mac, Raspberry Pi), then
play with `--theme private-mydog`. See [THEMES.md](THEMES.md#your-own-dog-from-a-photo).

See [THEMES.md](THEMES.md). The quickest start is to copy `themes/night`, which only replaces
a few files and borrows the rest from `default`.

Please use your own art and sounds (or ones with a licence that allows it) rather than
material ripped from commercial games.
