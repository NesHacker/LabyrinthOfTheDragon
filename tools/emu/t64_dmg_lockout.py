"""T64 - what an original Game Boy shows.

The game is Game Boy Color only. A monochrome console doesn't read the header's
color flag and runs the game, which stops in main() because it isn't a color
console. It used to stop on a white screen. It now draws the title's dragon
with a plate across its chest that reads "Here be dragons! / This labyrinth
needs / a Game Boy Color." (src/lockout.c).

PyBoy 2.7.0 hands any ROM the color boot values when cgb=False, so the game
would take its color path on a monochrome-looking screen. Booting with PyBoy's
own DMG boot ROM gives the monochrome values (A=$01), as a console does.

The plate's text is checked against assets/tiles/font.png, drawn cell by cell,
and the picture against itself: the title's wings are one wing mirrored, which
a monochrome console can't do with a flag, so the right half's outer columns
must be the left half's mirror image.
"""
import os, shutil, tempfile
from PIL import Image
from pyboy import PyBoy
import pyboy
from lotd import ROM, REPO, Checker

chk = Checker("t64_dmg_lockout")

LINES = ["Here be dragons!", "This labyrinth needs", "a Game Boy Color."]
PLATE_ROW = 15
BOOT = os.path.join(os.path.dirname(pyboy.__file__), "core", "bootrom_dmg.bin")


def boot_dmg():
    tmp = tempfile.mkdtemp(prefix="t64_")
    rom = os.path.join(tmp, "game.gbc")
    shutil.copy(ROM, rom)
    pb = PyBoy(rom, window="null", cgb=False, bootrom=BOOT, sound_emulated=False)
    pb.set_emulation_speed(0)
    return pb


def font_mask(ch):
    """The 8x8 ink of a character in the font's source image, as a set of
    (x, y). Ink is the image's black."""
    im = Image.open(os.path.join(REPO, "assets", "tiles", "font.png")).convert("RGB")
    c = ord(ch)
    x0, y0 = (c % 16) * 8, (c // 16) * 8
    return {(x, y) for y in range(8) for x in range(8)
            if im.getpixel((x0 + x, y0 + y)) == (0, 0, 0)}


def lum(p):
    return sum(p)


pb = boot_dmg()
pb.tick(300, True)
frame = pb.screen.image.convert("RGB")
pb.tick(60, True)
later = pb.screen.image.convert("RGB")
pb.stop(save=False)

# The screen shows something other than the blank it used to.
colors = {frame.getpixel((x, y)) for x in range(160) for y in range(144)}
chk("the screen has the picture's shades, not one flat color", len(colors) >= 3, len(colors))
chk("the screen holds still", list(frame.getdata()) == list(later.getdata()))

# The plate's three rows, cell by cell.
plate = frame.crop((0, PLATE_ROW * 8, 160, 144))
shades = sorted({plate.getpixel((x, y)) for x in range(160) for y in range(24)}, key=lum)
chk("the plate has two shades, ink and ground", len(shades) == 2, shades)
ink = shades[0]
if len(shades) != 2:
    for r, text in enumerate(LINES):
        chk(f"plate row {r + 1} reads {text!r}", False, "no plate")
else:
    for r, text in enumerate(LINES):
        first = (20 - len(text)) // 2
        wrong = []
        for cell in range(20):
            ch = text[cell - first] if 0 <= cell - first < len(text) else " "
            want = font_mask(ch) if ch != " " else set()
            got = {(x, y) for y in range(8) for x in range(8)
                   if plate.getpixel((cell * 8 + x, r * 8 + y)) == ink}
            if got != want:
                wrong.append((cell, ch))
        chk(f"plate row {r + 1} reads {text!r}", not wrong, wrong[:6])

# The title's PRESS START is gone: its eight cells, (6..13, 7), are one shade.
box = frame.crop((6 * 8, 7 * 8, 14 * 8, 8 * 8))
chk("no PRESS START on the plate screen", len({p for p in box.getdata()}) == 1)

# The dragon's wings: the outer columns of the right half mirror the left
# half. The art itself differs at ten pixels, read from the same region of the
# stock ROM's color title in PyBoy 2.7.0, so those may differ and no others. A
# pair of them that falls on the same shade is equal, so not all show.
ART_ASYMMETRY = {(26, 87), (26, 88), (26, 89), (20, 93), (11, 101), (10, 102),
                 (9, 104), (8, 105), (5, 111), (5, 112)}
bad = {(x, y) for y in range(7 * 8, PLATE_ROW * 8) for x in range(0, 6 * 8)
       if frame.getpixel((x, y)) != frame.getpixel((159 - x, y))} - ART_ASYMMETRY
wing = {frame.getpixel((x, y)) for y in range(7 * 8, PLATE_ROW * 8) for x in range(0, 6 * 8)}
chk("the wings are drawn", len(wing) >= 3, len(wing))
chk("the wings mirror left to right", not bad, sorted(bad)[:6])

# One color, one shade. The color title paints the dragon with several
# palettes, and a monochrome console has one. The same red must not be bright
# in the head's tiles and gray in the face's, which drew a darker block round
# the face, and a brighter color must never come out darker. The color title of
# the same ROM is the reference, and only pixels still for a few hundred frames
# count, which leaves the animated sprites out.
def color_frames():
    tmp = tempfile.mkdtemp(prefix="t64c_")
    rom = os.path.join(tmp, "game.gbc")
    shutil.copy(ROM, rom)
    pbc = PyBoy(rom, window="null", cgb=True, sound_emulated=False)
    pbc.set_emulation_speed(0)
    pbc.tick(1200, True)
    a = pbc.screen.image.convert("RGB")
    pbc.tick(97, True)
    b = pbc.screen.image.convert("RGB")
    pbc.stop(save=False)
    return a, b


# The face is the one place a color may differ: its yellow is the glow of the
# breath, its red the teeth and the eyes' outline, and they are drawn apart
# from the red around them (cells 8..11 of rows 11..14, the eyes in row 11).
YELLOW = (248, 216, 0)
RED = (152, 32, 24)
FACE = (8 * 8, 11 * 8, 12 * 8, 15 * 8)
EYES = (8 * 8, 11 * 8, 12 * 8, 12 * 8)


def inside(box, x, y):
    return box[0] <= x < box[2] and box[1] <= y < box[3]


ca, cb = color_frames()
shade_of = {}
face = {"glow": set(), "teeth": set(), "eye_red": set(), "face_base": set()}
for y in range(7 * 8, PLATE_ROW * 8):
    for x in range(160):
        if 6 * 8 <= x < 14 * 8 and y < 8 * 8:
            continue   # the color title's PRESS START
        c = ca.getpixel((x, y))
        if c != cb.getpixel((x, y)):
            continue
        d = frame.getpixel((x, y))
        if inside(FACE, x, y):
            if c == YELLOW:
                face["glow"].add(d)
            elif c == RED:
                face["eye_red" if inside(EYES, x, y) else "teeth"].add(d)
            else:
                face["face_base"].add((c, d))
        else:
            shade_of.setdefault(c, set()).add(d)
split = {c: sorted(v) for c, v in shade_of.items() if len(v) > 1}
chk("each color of the dragon is one shade", not split, dict(list(split.items())[:3]))
ordered = sorted(shade_of, key=lum)
inverted = [(c, d) for i, c in enumerate(ordered) for d in ordered[i + 1:]
            if min(shade_of[d])[0] < min(shade_of[c])[0] and lum(c) < lum(d) - 60]
chk("a brighter color is never a darker shade", not inverted, inverted[:3])

# The face: the glow is the brightest shade on the screen's dragon and the
# teeth are drawn in a shade of their own below it, so they show against the
# glow. The face's own colors stay one shade each, and the eyes' outline uses
# two shades, which is the dither.
white = max(p[0] for p in frame.getdata())
chk("the mouth's glow is white", face["glow"] == {(white,) * 3}, face["glow"])
chk("the teeth are darker than the glow",
    face["teeth"] and all(p[0] < white for p in face["teeth"]), face["teeth"])
chk("the face's other colors are one shade each",
    len({c for c, _ in face["face_base"]}) == len(face["face_base"]),
    sorted(face["face_base"])[:4])
chk("the eyes' outline is dithered", len(face["eye_red"]) == 2, face["eye_red"])

out = os.environ.get("LOTD_SHOTS")
if out:
    frame.save(os.path.join(out, "t64_dmg_lockout.png"))
chk.summary()
