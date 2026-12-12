"""T65 - the status menu names the floor the hero is on.

The menu's floor number is drawn when the map starts. Taking a stairway to
another floor changes the floor without starting the map again, so the number
has to be redrawn on the way. The menu is opened on floor 1, then again after
each of the first two stairways down, and its number must match the floor.
"""
import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "playtest"))
from lotd import *
from helpers import *
from starts import start_on

chk = Checker("t65_menu_floor")
MENU_COL, MENU_ROW = 18, 18


def menu_floor(g):
    """The floor number the status menu shows, read from the window map after
    opening it with START and closing it again with B."""
    g.press("START")
    g.tick(30)
    shown = g.window_text(MENU_COL, MENU_ROW, 1)
    g.press("B")
    g.tick(30)
    return shown


g, st = start_on(1, tag="t65")
g.wr8(PL + POFF["has_torch"], 1)
g.wr8(PL + POFF["torch_gauge"], 32)
g.wr8(PL + POFF["torch_color"], 1)

chk("T65 the menu shows floor 1 on floor 1", current_floor(g) == 1 and menu_floor(g) == "1",
    f"floor={current_floor(g)}")

# The stairs are taken through the game's own exit code, which the helper
# drives: floor 1's stairs are gated by its boss, and this checks the menu
# rather than the gate.
for floor, x, y in ((2, 10, 13), (3, 10, 13)):
    arrived = reenter_floor(g, floor, x, y)
    shown = menu_floor(g)
    chk(f"T65 after the stairs down to floor {floor} the menu shows {floor}",
        arrived and current_floor(g) == floor and shown == str(floor),
        f"floor={current_floor(g)} shown={shown!r}")

g.close()
chk.summary()
