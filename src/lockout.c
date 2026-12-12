// What a monochrome console shows. Bank 7 has the most headroom, and the only
// entry point is BANKED. Nothing here switches banks itself: the tile loader
// does it from bank 0, since code can't switch away from the bank it runs in.
#pragma bank 7

#include <gb/gb.h>
#include <stdint.h>

#include "core.h"
#include "lockout.h"

/**
 * The game is color only, and its color code can't run on a monochrome
 * console, so main() lands here. The title's dragon is drawn from the
 * background tiles that sit in VRAM bank 0, with a plate across its chest that
 * says what is needed, and the game stops.
 */

/**
 * Monochrome shades for the picture: white, light gray, dark gray, black for
 * color numbers 0 to 3, which the title's art maps to a dark picture, a light
 * plate and black text.
 */
#define LOCKOUT_BGP 0xE4

#define MAP_W 20
#define MAP_CELLS 360

/**
 * Attribute bits of a title map cell that a monochrome console can't apply.
 */
#define FLIP_H 0x20
#define FLIP_V 0x40

/**
 * The plate across the dragon's chest starts at this tilemap row.
 */
#define PLATE_ROW 15

/**
 * The row of the face's cells that holds the eyes. The rows below it hold the
 * nose and the mouth.
 */
#define EYE_ROW 11

/**
 * Tiles the plate's characters take: the top of the tile numbers, which the
 * picture above the plate never uses. The first is the blank that fills the
 * plate. GLYPH_TILES is the length of `glyphs` in show_color_required.
 */
#define GLYPH_TILES 23
#define GLYPH_TILE ((uint8_t)(256 - GLYPH_TILES))

/**
 * Where the copies of tiles go, and how many fit. A copy is a tile that a flip
 * or a different palette's shades make unlike the tile in VRAM: the picture
 * needs 35, and the characters start at GLYPH_TILE.
 */
#define FIRST_COPY_TILE 181
#define MAX_COPIES (GLYPH_TILE - FIRST_COPY_TILE)

/**
 * The title paints the dragon with several color palettes, and a monochrome
 * console has one, so a color number would draw as the same shade in every
 * tile. The head's red is bright in the head's tiles and dull in the face's,
 * which showed as a darker block round the face. Each palette is given a class,
 * and each class a table from the color number a tile holds to the shade that
 * color is closest to. The dragon's colors, brightest first, are a yellow, a
 * red, a dark red, a red close to black and the background's black. They fit
 * four shades by joining the two brightest, and by joining the near black with
 * the black. The wings and the head hold their colors as numbers (class 0, the
 * shades as they are), so the face (class 1) and the body (class 2) are drawn to
 * agree with them.
 *
 * The face is the exception where it must be: its yellow is the glow of the
 * dragon's breath in the mouth and eyes, and its red is the teeth and the eyes'
 * outline. The mouth keeps the glow white and draws the red in the face's light
 * gray, so the teeth show as points cutting into the glow, as they do against
 * the yellow on the color title. The eyes (class 3) keep the red white on every
 * other pixel, which shows their outline without a fifth shade.
 */
static const uint8_t class_shade[4][4] = {
  { 0, 1, 2, 3 },
  { 0, 1, 1, 2 },
  { 1, 2, 3, 3 },
  { 0, 0, 1, 2 },
};

static uint8_t palette_class(uint8_t palette, uint8_t y) {
  if (palette == 1)
    return y == EYE_ROW ? 3 : 1;
  if (palette == 3)
    return 2;
  return 0;
}

/**
 * Redraws a tile's 16 bytes in a class's shades.
 */
static void shade_tile(uint8_t *data, uint8_t class) {
  uint8_t r, b, lo, hi, new_lo, new_hi, color, shade;
  if (class == 0)
    return;
  for (r = 0; r < 8; r++) {
    lo = data[r * 2];
    hi = data[r * 2 + 1];
    new_lo = 0;
    new_hi = 0;
    for (b = 0; b < 8; b++) {
      color = ((lo >> b) & 1) | (((hi >> b) & 1) << 1);
      shade = class_shade[class][color];
      // The eyes' red outline alternates white and light on a checkerboard,
      // which reads as a tone between the glow and the face.
      if (class == 3 && color == 1 && ((b + r) & 1))
        shade = 1;
      new_lo |= (shade & 1) << b;
      new_hi |= (shade >> 1) << b;
    }
    data[r * 2] = new_lo;
    data[r * 2 + 1] = new_hi;
  }
}

/**
 * Where a background tile number lives in VRAM. Numbers 0 to 127 are at $9000,
 * and 128 to 255 at $8800, which is $8000 plus the number.
 */
static uint8_t *tile_vram(uint8_t id) {
  return (uint8_t *)(id < 128 ? 0x9000 + (uint16_t)id * BYTES_PER_TILE
                              : 0x8000 + (uint16_t)id * BYTES_PER_TILE);
}

static uint8_t reverse_bits(uint8_t b) {
  uint8_t r = 0, i;
  for (i = 0; i < 8; i++) {
    r = (r << 1) | (b & 1);
    b >>= 1;
  }
  return r;
}

void show_color_required(void) BANKED {
  static const Tileset title_tiles = { 224, 1, tile_title };
  static const Tileset title_map = { 45, 1, tilemap_title_screen };
  static const Tileset font = { 128, 10, tile_data_font };
  static const char glyphs[GLYPH_TILES + 1] = " Herbdagons!ThilytGmBC.";
  static const char *const lines[3] = {
    "Here be dragons!",
    "This labyrinth needs",
    "a Game Boy Color.",
  };
  uint8_t copy_tile[MAX_COPIES];
  uint8_t copy_flip[MAX_COPIES];
  uint8_t copy_class[MAX_COPIES];
  uint8_t copies = 0;
  uint8_t claim[224];
  uint8_t cell[BYTES_PER_TILE];
  uint8_t tile[BYTES_PER_TILE];
  uint8_t row[MAP_W];
  uint16_t n;
  uint8_t x, y, i, j, t, id, flip, class;

  DISPLAY_OFF;
  BGP_REG = LOCKOUT_BGP;
  SCX_REG = 0;
  SCY_REG = 0;
  core.load_tiles(&title_tiles, (uint8_t *)0x9000, 0, 128);
  core.load_tiles(&title_tiles, (uint8_t *)0x8800, 128, 96);

  // The picture's tile numbers. The map is read through the tile loader, 8
  // cells at a time. A tile keeps its number for the first class that draws it
  // unflipped, and any other use (flipped, or in another class's shades) gets
  // a copy. The plate's rows get a blank, and the title's PRESS START is left
  // out.
  for (i = 0; i < 224; i++)
    claim[i] = 0xFF;
  for (i = 0; i < MAP_CELLS / 8; i++) {
    core.load_tiles(&title_map, cell, i, 1);
    for (t = 0; t < 8; t++) {
      n = (uint16_t)i * 8 + t;
      x = n % MAP_W;
      y = n / MAP_W;
      id = cell[t * 2];
      flip = cell[t * 2 + 1] & (FLIP_H | FLIP_V);
      class = palette_class(cell[t * 2 + 1] & 7, y);
      if (y >= PLATE_ROW) {
        id = GLYPH_TILE;
      } else if (y == 7 && x >= 6 && x <= 13) {
        id = 0;
      } else if (!flip && (claim[id] == 0xFF || claim[id] == class)) {
        claim[id] = class;
      } else {
        for (j = 0; j < copies; j++)
          if (copy_tile[j] == id && copy_flip[j] == flip
              && copy_class[j] == class)
            break;
        if (j == copies) {
          copy_tile[j] = id;
          copy_flip[j] = flip;
          copy_class[j] = class;
          copies++;
        }
        id = FIRST_COPY_TILE + j;
      }
      set_bkg_tile_xy(x, y, id);
    }
  }

  for (i = 0; i < 224; i++)
    if (claim[i] != 0xFF)
      shade_tile(tile_vram(i), claim[i]);

  for (j = 0; j < copies; j++) {
    core.load_tiles(&title_tiles, cell, copy_tile[j], 1);
    for (i = 0; i < 8; i++) {
      t = (copy_flip[j] & FLIP_V) ? 7 - i : i;
      tile[i * 2] = cell[t * 2];
      tile[i * 2 + 1] = cell[t * 2 + 1];
      if (copy_flip[j] & FLIP_H) {
        tile[i * 2] = reverse_bits(tile[i * 2]);
        tile[i * 2 + 1] = reverse_bits(tile[i * 2 + 1]);
      }
    }
    shade_tile(tile, copy_class[j]);
    set_bkg_data(FIRST_COPY_TILE + j, 1, tile);
  }

  for (i = 0; glyphs[i]; i++)
    core.load_tiles(&font, tile_vram(GLYPH_TILE + i), glyphs[i], 1);

  for (y = 0; y < 3; y++) {
    for (x = 0; x < MAP_W; x++)
      row[x] = GLYPH_TILE;
    for (i = 0; lines[y][i]; i++) {}
    x = (MAP_W - i) / 2;
    for (i = 0; lines[y][i]; i++, x++) {
      for (t = 0; glyphs[t] != lines[y][i]; t++) {}
      row[x] = GLYPH_TILE + t;
    }
    set_bkg_tiles(0, PLATE_ROW + y, MAP_W, 1, row);
  }
  SHOW_BKG;
  DISPLAY_ON;
  while (1)
    wait_vbl_done();
}
