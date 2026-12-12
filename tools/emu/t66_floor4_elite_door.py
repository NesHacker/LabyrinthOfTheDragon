"""T66 - floor 4's elite door opens for one lever combination and no other.

The west wing's door (1,8) leads to the elite's room. It stands open only while
the west lever (1,17) is off and the central (10,16) and east (19,17) levers are
on, and every pull checks that again, so the order the two levers are pulled in
doesn't matter, pulling the west lever shuts it, and pulling a lever twice puts
it back. Each case pulls the levers through the game's own interaction, then
steps up into the door from (1,9).
"""
import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "playtest"))
from lotd import *
from helpers import *
from starts import start_on

chk = Checker("t66_floor4_elite_door")
WEST, CENTRAL, EAST = (1, 18, "UP"), (10, 17, "UP"), (18, 17, "RIGHT")
DOOR = (1, 9)
CASES = [
    ("central then east", [CENTRAL, EAST], True),
    ("east then central", [EAST, CENTRAL], True),
    ("only the central", [CENTRAL], False),
    ("west, central and east", [WEST, CENTRAL, EAST], False),
    ("central, east, then central again", [CENTRAL, EAST, CENTRAL], False),
    ("central, east, then west", [CENTRAL, EAST, WEST], False),
]

for label, pulls, opens in CASES:
    g, _ = start_on(4, tag="t66")
    g.wr8(PL + POFF["has_torch"], 1)
    g.wr8(PL + POFF["torch_gauge"], 32)
    g.wr8(PL + POFF["torch_color"], 1)
    for x, y, d in pulls:
        g.teleport(x, y, d)
        g.tick(5)
        g.interact()
        g.tick(30)
        g.close_textboxes()
        g.tick(10)
    g.teleport(*DOOR, "UP")
    g.tick(5)
    moved = g.step("UP")
    g.wait_map_idle(600)
    inside = g.pos()[1] < DOOR[1] - 1
    chk(f"T66 {label}: the door {'opens' if opens else 'stays shut'}",
        moved == opens and inside == opens, f"moved={moved} pos={g.pos()}")
    g.close()
chk.summary()
