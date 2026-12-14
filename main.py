"""Start the game.

    python main.py                  # use settings.json
    python main.py --theme night    # pick a theme
    python main.py --fullscreen     # or --windowed
    python main.py --list-themes
"""
import argparse

from settings import load_settings
from theme import list_themes


def main():
    parser = argparse.ArgumentParser(description="A customizable light-gun shooting game.")
    parser.add_argument("--theme", help="theme folder name under themes/")
    parser.add_argument("--fullscreen", action="store_true", help="run full screen")
    parser.add_argument("--windowed", action="store_true", help="run in a window")
    parser.add_argument("--no-crosshair", action="store_true", help="hide the crosshair (for real light guns)")
    parser.add_argument("--no-reload", action="store_true", help="classic 3 shots per wave, no reloading")
    parser.add_argument("--reload", action="store_true", help="magazine and reloading (overrides settings.json)")
    parser.add_argument("--smoothing", type=float, metavar="N",
                        help="steady a shaky pointer: 0 = off, 0.7 = default, up to 0.9")
    parser.add_argument("--list-themes", action="store_true", help="print available themes and exit")
    args = parser.parse_args()

    if args.list_themes:
        print("\n".join(list_themes()))
        return

    settings = load_settings()
    if args.fullscreen:
        settings["fullscreen"] = True
    if args.windowed:
        settings["fullscreen"] = False
    if args.no_crosshair:
        settings["show_crosshair"] = False
    if args.no_reload:
        settings["reload"]["enabled"] = False
    if args.reload:
        settings["reload"]["enabled"] = True
    if args.smoothing is not None:
        settings["aim_smoothing"] = args.smoothing

    from game import Game  # imported here so --list-themes doesn't open a window
    Game(settings, args.theme).run()


if __name__ == "__main__":
    main()
