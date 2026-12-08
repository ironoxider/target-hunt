"""Builds a standalone copy of the game that runs without Python installed.

Run it on the kind of computer you want to build for (Windows builds a Windows app, a Mac builds
a Mac app). Easiest is double-clicking Build-App.bat (Windows) or Build-App.command (Mac), or:

    python tools/build_app.py

The result goes in dist/: a TargetHunt folder plus a TargetHunt-<system>.zip of it to share.
themes/ and settings.json are copied next to the app as ordinary files, so the built game can
still be reskinned and tuned without rebuilding.
"""
import os
import platform
import shutil
import subprocess
import sys
import venv

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BUILD_ENV = os.path.join(ROOT, "build", "env")
DIST = os.path.join(ROOT, "dist")
NAME = "TargetHunt"
EXTRA_FILES = ["settings.json", "README.md", "THEMES.md"]
EXTRA_DIRS = ["themes"]


def env_python():
    sub = "Scripts" if os.name == "nt" else "bin"
    exe = "python.exe" if os.name == "nt" else "python"
    return os.path.join(BUILD_ENV, sub, exe)


def run(*cmd):
    print(">", " ".join(cmd))
    subprocess.check_call(cmd, cwd=ROOT)


def main():
    system = {"Windows": "windows", "Darwin": "mac", "Linux": "linux"}.get(platform.system(), platform.system().lower())

    if not os.path.exists(env_python()):
        print("Creating build environment...")
        venv.create(BUILD_ENV, with_pip=True)
    py = env_python()
    run(py, "-m", "pip", "install", "--upgrade", "pip")
    run(py, "-m", "pip", "install", "-r", "requirements.txt", "pyinstaller")

    pyi_dist = os.path.join(ROOT, "build", "pyinstaller-dist")
    run(py, "-m", "PyInstaller", "main.py",
        "--name", NAME,
        "--windowed",  # no console window
        "--noconfirm", "--clean",
        "--distpath", pyi_dist,
        "--workpath", os.path.join(ROOT, "build", "pyinstaller"),
        "--specpath", os.path.join(ROOT, "build"))

    # The game looks for themes/ and settings.json next to its program file
    # (on a Mac, next to the .app), so put them there.
    out = os.path.join(DIST, NAME)
    shutil.rmtree(out, ignore_errors=True)
    if system == "mac":
        os.makedirs(out)
        shutil.copytree(os.path.join(pyi_dist, NAME + ".app"), os.path.join(out, NAME + ".app"), symlinks=True)
    else:
        shutil.copytree(os.path.join(pyi_dist, NAME), out)
    for name in EXTRA_FILES:
        shutil.copy2(os.path.join(ROOT, name), out)
    for name in EXTRA_DIRS:
        shutil.copytree(os.path.join(ROOT, name), os.path.join(out, name))

    archive = shutil.make_archive(os.path.join(DIST, f"{NAME}-{system}"), "zip", DIST, NAME)
    if system == "windows":
        how = rf"dist\{NAME}\{NAME}.exe"
    elif system == "mac":
        how = f"dist/{NAME}/{NAME}.app"
    else:
        how = f"dist/{NAME}/{NAME}"
    print(f"\nBuilt! Start the game with: {how}")
    print(f"To share it, send: {archive}")


if __name__ == "__main__":
    main()
