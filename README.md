# Target Hunt

A light-gun shooting game in pygame with swappable themes. The targets, background, dog and
sound effects are all loaded from a theme folder, so you can reskin the game without touching code.

## Run it

```bash
pip install -r requirements.txt
python main.py
```

Options: `--theme night`, `--fullscreen`, `--windowed`, `--no-crosshair`, `--list-themes`.

## Controls

| Action | Input |
|---|---|
| Aim | Mouse, or a light gun that acts as a mouse |
| Shoot | Left click, Space, or any gamepad button |
| Menu | Shoot a button, or Enter = start, C = calibrate, T = next theme |
| Back / quit | Esc |
| Toggle fullscreen | F11 |

## How a game works

Each round has 5 waves of 2 targets. You get 3 shots per wave. Targets fly away when you run
out of shots or time. Hit enough targets (the marker on the hit tracker) to go to the next
round, which is faster. Hit them all for a perfect-round bonus. Every number here is in
`settings.json` under `gameplay`.

## Project layout

```
main.py          start-up and command-line options
game.py          game states (menu, calibrate, intro, wave, dog reaction, round end), HUD, main loop
entities.py      Target and Dog behaviour
theme.py         loads theme.json, sprite sheets and sounds
gun_input.py     the input layer and calibration
settings.py      reads settings.json
settings.json    screen size, crosshair, gameplay numbers
themes/          one folder per theme (see THEMES.md)
tools/make_themes.py   draws and synthesizes the placeholder 'default' and 'night' themes
```

## Using a light gun

The game only reads the pointer position and a trigger, so any gun that shows up as a USB
mouse works as-is (GUN4IR, Samco, Sinden, or a Wii Remote through a mouse-mapping tool).

1. Run in fullscreen (`--fullscreen`) so the gun's screen edges match the game's.
2. Choose **CALIBRATE** and shoot the five targets. The correction is saved to `calibration.json`.
   Press R on the calibration screen to clear it.
3. Once aiming is accurate, try `--no-crosshair` for the real light-gun feel.

To support a device that doesn't act as a mouse (for example reading a Wii Remote directly,
or a webcam tracking an IR dot), write a subclass of `GunInput` in `gun_input.py` with
`raw_aim()` and `is_trigger(event)`, and use it in `Game.__init__` in place of `PointerGun`.

## Making your own theme

See [THEMES.md](THEMES.md). The quickest start is to copy `themes/night`, which only replaces
a few files and borrows the rest from `default`.

Please use your own art and sounds (or ones with a licence that allows it) rather than
material ripped from commercial games.
