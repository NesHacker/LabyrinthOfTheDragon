"""T67 - what a death keeps and what it puts back, against the manual.

The manual's "If you fall" says the hero wakes at the entrance to the first
floor with the level, abilities, items and torch, but not the magic keys, and
the torch is out. The labyrinth resets around them: chests full, doors shut,
every boss back in place, and only the last floor's healing mirrors stay used.
(t50 covers the torch going out and the encounter ramp starting over.)

The hero is on floor 2 with its chests opened, doors unlocked, levers pulled,
sconces lit and bosses gone, then dies to poison in a random fight. The floor
state afterwards is floor 1's own, read from a fresh start on floor 1.
"""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "playtest"))
from lotd import *
from helpers import *
from starts import start_on

chk = Checker("t67_death_loop")
FIGHTER = 1
P_EFFECTS = SYM["encounter"] + 209
POISONED, S_TIER, PERPETUAL = (3, 0x08), 3, 0xFF
STATE8 = ["flags_chest_open", "flags_chest_locked", "flags_lever_on", "flags_lever_stuck",
          "flags_sconce_lit", "npc_visible"]
ITEMS = {"POTION": 3, "ETHER": 2}


def floor_state(g):
    s = {n: g.rd8(SYM[n]) for n in STATE8}
    s["flags_door_locked"] = g.get16("flags_door_locked")
    return s


def kept(g):
    inv = SYM["inventory"]
    return dict(level=g.rd8(PL + POFF["level"]), abilities=g.rd8(PL + POFF["ability_flags"]),
                max_hp=g.rd16(PL + POFF["max_hp"]), has_torch=g.rd8(PL + POFF["has_torch"]),
                items=[g.rd8(inv + 4 * i + 1) for i in range(len(ITEM_NAMES))])


# What floor 1 looks like to a hero who has just arrived.
g1, _ = start_on(1, tag="t67f1")
floor1_state, floor1_pos = floor_state(g1), g1.pos()
g1.close()

g, _ = start_on(2, class_id=FIGHTER, level=15, items=ITEMS, keys=2, tag="t67")
chk("T67 the hero is on floor 2 with two magic keys", current_floor(g) == 2 and g.rd8(PL + POFF["magic_keys"]) == 2)
# Floor 2 as a player would leave it: everything opened, pulled, lit and beaten.
for n in ("flags_chest_open", "flags_lever_on", "flags_sconce_lit"):
    g.wr8(SYM[n], 0xFF)
for n in ("flags_chest_locked", "flags_lever_stuck", "npc_visible"):
    g.wr8(SYM[n], 0)
g.wr16(SYM["flags_door_locked"], 0)
g.wr8(SYM["healing_mirrors_used"], 0x03)
before = kept(g)
chk("T67 the floor was changed from its starting state", floor_state(g) != floor1_state)

fought = g.walk_until_battle(("UP", "DOWN", "LEFT", "RIGHT"), max_steps=400) and \
    g.wait_for(lambda: at_menu(g), 1800)
chk("T67 a random fight starts on floor 2", fought, f"gs={g.gs()} pos={g.pos()}")
if fought:
    for off, value in enumerate((1, POISONED[0], POISONED[1], PERPETUAL, S_TIER)):
        g.wr8(P_EFFECTS + off, value)
    g.wr16(PL + POFF["hp"], 1)
    g.wr8(PL + POFF["torch_gauge"], 20)
    g.battle_menu_goto(0); g.press("a", wait=12); g.press("a", wait=1)
    for frame in range(6000):
        if g.gs() == GS["WORLD_MAP"] and current_floor(g) == 1 and g.ms() == MS["WAITING"]:
            break
        if frame % 10 == 0:
            g.pb.button_press("a")
        elif frame % 10 == 2:
            g.pb.button_release("a")
        g.tick(1)
    g.pb.button_release("a")
    g.wait_map_idle(600)
    g.wait_for(lambda: not g.rd8(SYM["execute_on_init"]), 60)
    g.tick(4)

awake = g.gs() == GS["WORLD_MAP"] and current_floor(g) == 1
chk("T67 the hero dies and wakes on floor 1", awake, f"gs={g.gs()} floor={current_floor(g)}")
if awake:
    after = kept(g)
    chk("T67 at the entrance to the first floor", g.pos() == floor1_pos, f"{g.pos()} vs {floor1_pos}")
    chk("T67 level, abilities and torch are kept", all(after[k] == before[k] for k in ("level", "abilities", "max_hp", "has_torch")),
        f"{before} -> {after}")
    chk("T67 the items are kept", after["items"] == before["items"], f"{before['items']} -> {after['items']}")
    chk("T67 the magic keys are lost", g.rd8(PL + POFF["magic_keys"]) == 0, g.rd8(PL + POFF["magic_keys"]))
    chk("T67 the torch is out", g.rd8(PL + POFF["torch_gauge"]) == 0, g.rd8(PL + POFF["torch_gauge"]))
    now = floor_state(g)
    chk("T67 chests, doors, levers, sconces and bosses are floor 1's own again",
        now == floor1_state, {k: (floor1_state[k], now[k]) for k in now if now[k] != floor1_state[k]})
    chk("T67 the last floor's healing mirrors stay used", g.rd8(SYM["healing_mirrors_used"]) == 0x03,
        g.rd8(SYM["healing_mirrors_used"]))
g.close()
chk.summary()
