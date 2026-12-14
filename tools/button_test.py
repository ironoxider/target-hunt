"""Show what each button of a light gun, Wii Remote or gamepad sends to the computer.

    .venv/bin/python tools/button_test.py        (Linux, Mac, Raspberry Pi)
    .venv\\Scripts\\python tools\\button_test.py   (Windows)

Press each button one at a time and note what appears. Close the window to stop.
Everything is also printed in the terminal, so it can be copied.
"""
import os

os.environ.setdefault("PYGAME_HIDE_SUPPORT_PROMPT", "1")
import pygame  # noqa: E402

MOUSE = {1: "left click", 2: "middle click", 3: "right click", 4: "wheel up", 5: "wheel down"}


def describe(e):
    if e.type == pygame.KEYDOWN:
        return f"KEY  {pygame.key.name(e.key)}"
    if e.type == pygame.MOUSEBUTTONDOWN:
        return f"MOUSE  {MOUSE.get(e.button, 'button %d' % e.button)}"
    if e.type == pygame.MOUSEWHEEL:
        return f"MOUSE  wheel {e.y:+d}"
    if e.type == pygame.JOYBUTTONDOWN:
        return f"GAMEPAD {e.joy}  button {e.button}"
    if e.type == pygame.JOYHATMOTION and e.value != (0, 0):
        return f"GAMEPAD {e.joy}  d-pad {e.value}"
    if e.type == pygame.JOYAXISMOTION and abs(e.value) > 0.6:
        return f"GAMEPAD {e.joy}  stick/axis {e.axis} {'+' if e.value > 0 else '-'}"
    if e.type == pygame.JOYDEVICEADDED:
        j = pygame.joystick.Joystick(e.device_index)
        return f"GAMEPAD connected: {j.get_name()}"
    return None


def main():
    pygame.init()
    screen = pygame.display.set_mode((640, 420))
    pygame.display.set_caption("Button test - close the window to stop")
    font = pygame.font.Font(None, 30)
    lines = ["Press each button, one at a time."]
    last_axis = {}
    clock = pygame.time.Clock()
    while True:
        for e in pygame.event.get():
            if e.type == pygame.QUIT:
                pygame.quit()
                return
            if e.type == pygame.JOYAXISMOTION:  # report a stick once per push, not every wobble
                key = (e.joy, e.axis)
                pushed = abs(e.value) > 0.6
                if last_axis.get(key) == pushed:
                    continue
                last_axis[key] = pushed
            text = describe(e)
            if text:
                print(text, flush=True)
                lines = (lines + [text])[-11:]
        screen.fill((20, 24, 40))
        x, y = pygame.mouse.get_pos()
        pygame.draw.circle(screen, (255, 210, 60), (x, y), 8, 2)
        for i, line in enumerate(lines):
            screen.blit(font.render(line, True, (235, 235, 235)), (20, 20 + i * 34))
        screen.blit(font.render("Pointer: %d, %d" % (x, y), True, (140, 200, 255)), (20, 390))
        pygame.display.flip()
        clock.tick(60)


if __name__ == "__main__":
    main()
