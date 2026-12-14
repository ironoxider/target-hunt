"""Loads settings.json and fills in defaults for anything missing."""
import copy
import json
import os
import sys

# The folder holding settings.json and themes/. In a PyInstaller build that's the folder with
# the executable, so themes stay editable files rather than being sealed inside the app.
if getattr(sys, "frozen", False):
    BASE_DIR = os.path.dirname(os.path.abspath(sys.executable))
    marker = ".app" + os.sep + "Contents" + os.sep + "MacOS"
    if BASE_DIR.endswith(marker):  # macOS app bundle: use the folder the .app sits in
        BASE_DIR = os.path.dirname(BASE_DIR[: -len(os.sep + "Contents" + os.sep + "MacOS")])
else:
    BASE_DIR = os.path.dirname(os.path.abspath(__file__))
SETTINGS_PATH = os.path.join(BASE_DIR, "settings.json")
CALIBRATION_PATH = os.path.join(BASE_DIR, "calibration.json")
THEMES_DIR = os.path.join(BASE_DIR, "themes")

DEFAULTS = {
    "theme": "default",
    "fullscreen": False,
    "screen_width": 960,
    "screen_height": 720,
    "fps": 60,
    "show_crosshair": True,
    "shot_flash": True,
    "volume": 0.8,
    "hit_padding": 10,  # extra pixels around a target that still count as a hit
    "aim_smoothing": 0.7,  # 0 = exact; higher steadies a shaky pointer (Wii Remote) but lags a little; max 0.9
    "popups_enabled": True,  # random pop-ups such as Toasty (theme.json "popups")
    "secrets_enabled": True,  # secret actions such as the rick roll (theme.json "secrets")
    # Magazine-and-reload shooting. Set "enabled" to false for the classic 3 shots per wave.
    "reload": {
        "enabled": True,
        "magazine_size": 6,  # shots before you must reload; refilled at the start of each round
        "reload_time": 0.8,  # seconds a reload takes (you can't shoot meanwhile)
        "offscreen_reload": True,  # shooting at the very edge of the screen reloads (light guns)
    },
    "gameplay": {
        "targets_per_wave": 2,
        "waves_per_round": 5,
        "shots_per_wave": 3,
        "wave_time": 7.0,
        "base_speed": 200,
        "speed_increase_per_round": 25,
        "max_speed": 520,
        "points_per_hit": 500,
        "perfect_round_bonus": 5000,
        "hits_needed_start": 6,
        "hits_needed_max": 9,
        "flyer_points_per_escape": 1500,  # Shooter vs Flyer: player 2's reward when their bird gets away
        "flyer_speed": 1.15,  # player 2's bird speed, compared with the other birds
    },
}


def deep_merge(base, override):
    """Return a copy of base with override's values layered on top (dicts merge recursively)."""
    result = copy.deepcopy(base)
    for key, value in override.items():
        if isinstance(value, dict) and isinstance(result.get(key), dict):
            result[key] = deep_merge(result[key], value)
        else:
            result[key] = copy.deepcopy(value)
    return result


def load_settings(path=SETTINGS_PATH):
    data = {}
    if os.path.exists(path):
        with open(path, encoding="utf-8") as f:
            data = json.load(f)
    return deep_merge(DEFAULTS, data)
