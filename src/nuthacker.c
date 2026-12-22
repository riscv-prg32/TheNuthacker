/*
 * The Nuthacker - a PRG32 Christmas platform game, freely inspired by
 * E. T. A. Hoffmann's "Nutcracker and Mouse King" and "The Educated Cat".
 *
 * One translation unit: this file includes the generated art, stages and music
 * (src/gen, made by tools/), the rules (nh_game.h) and the sequencer
 * (nh_music.h), and shows the game.
 *
 * The renderer works one screen row at a time. A 320-byte row buffer receives
 * the sky, two parallax layers, the tiles, the sprites and the text; the row
 * is hashed, and only a row that differs from the last frame reaches the
 * firmware's indexed framebuffer, as runs of one palette index
 * (prg32_gfx_rect_indexed). No whole picture is kept in the cartridge.
 *
 * Portable cartridges carry no relocations: no pointer may appear in
 * initialised static data (tools/check_relocatable.py proves it).
 */
#include "prg32.h"
#include <stddef.h>

#ifndef NH_HOST
void *memset(void *dst, int value, size_t n) __attribute__((optimize("no-tree-loop-distribute-patterns")));
void *memcpy(void *dst, const void *src, size_t n) __attribute__((optimize("no-tree-loop-distribute-patterns")));
void *memset(void *dst, int value, size_t n) {
    unsigned char *d = (unsigned char *)dst;
    while (n--) *d++ = (unsigned char)value;
    return dst;
}
void *memcpy(void *dst, const void *src, size_t n) {
    unsigned char *d = (unsigned char *)dst;
    const unsigned char *s = (const unsigned char *)src;
    while (n--) *d++ = *s++;
    return dst;
}
#endif

#define NH_NOTE_ON(ch, inst, note, vol, pan) \
    prg32_audio_note_on_pan((uint8_t)(ch), (uint8_t)(inst), (uint8_t)(note), (uint8_t)(vol), (int8_t)(pan))
#define NH_NOTE_OFF(ch) prg32_audio_note_off((uint8_t)(ch))

#include "gen/art.inc"
#include "gen/levels.inc"
#include "gen/music.inc"
#include "nh_game.h"
#include "nh_music.h"

#define SCORE_GAME "NUTHACKER"
#define NET_SIGNATURE "the-nuthacker-3"   /* 1.2: thirteen chapters */
#define TICK_MS 33u
#define MAX_CATCH_UP 3u
#define MAX_SPR 64
#define MAX_TEXT 40
#define BOARD_N 10
#define SAVE_BOARD 1u
#define SAVE_PREFS 2u
#define SAVE_SCHEMA 0x4e480001u
#define IDLE_TO_DEMO 240
#define MAX_PEERS 7
#define SNOW_N 36
#define MAX_BGP 12

enum { APP_TITLE, APP_CARD, APP_PLAY, APP_PAUSE, APP_CLEAR, APP_GAMEOVER, APP_ENDING, APP_BOARD, APP_CREDITS };
enum { MENU_START, MENU_HERO, MENU_STAGE, MENU_PARTY, MENU_SOUND, MENU_BOARD, MENU_NAME, MENU_CREDITS, MENU_COUNT };

/* colours of the fixed palette */
#define C_BLACK 0
#define C_WHITE 1
#define C_SHADOW 2
#define C_GOLD 3
#define C_GOLDD 4
#define C_RED 5
#define C_REDD 6
#define C_GREEN 7
#define C_LGREY 8
#define C_GREY 9
#define C_DGREY 10
#define C_CREAM 11
#define C_BLUE 15
#define C_TITLE 224     /* gold ramp, 16 */
#define C_TITLE_RED 240 /* red ramp, 16 */

typedef struct {
    int16_t x, y;
    uint8_t prop, mirror, layer;
} bgp_t;

typedef struct {
    int16_t x, y;
    uint8_t frame, flip, mode, scale;   /* mode 0 normal, 1 white, 2 ghost (every other pixel) */
} spr_t;

typedef struct {
    int16_t x, y;
    uint8_t color, scale, len, ramp;
    char s[40];
} text_t;

typedef struct {
    uint32_t id;
    int16_t x, y;
    uint8_t hero, frame, flip, stage, state, active;
    uint32_t score;
} peer_t;

typedef struct {
    char name[12];
    uint32_t score;
    uint8_t stage, hero, party, pad;
} board_entry_t;

typedef struct {
    uint32_t magic;
    uint32_t count;
    board_entry_t e[BOARD_N];
} board_t;

typedef struct {
    uint32_t magic;
    uint8_t hero, party, sound, max_stage;
    uint32_t games, best;
} prefs_t;

static struct {
    uint8_t line[VIEW_W + 32];
    uint32_t row_hash[VIEW_H];
    uint8_t far_top[VIEW_W], mid_top[VIEW_W];
    uint8_t far_kind, mid_kind, sky_flags;
    bgp_t bgp[MAX_BGP];
    int bgp_n;
    uint16_t palette[112];          /* the stage's palette, for cycling */
    spr_t spr[MAX_SPR];
    int spr_count;
    text_t text[MAX_TEXT];
    int text_count;
    uint8_t credits_end;            /* the credits after the ending, not from the menu */
    int16_t snow_x[SNOW_N], snow_y[SNOW_N];
    uint8_t snow_s[SNOW_N];

    uint8_t app, menu, demo, demo_stage, card_stage, paused_sel, menu_stage_value;
    uint16_t app_tick, idle;
    uint32_t last_ms, accum, prev_in, pressed_acc;
    int32_t title_scroll;

    uint8_t pal_stage, light;       /* light: what battle_light() last set */
    int8_t shake_x, shake_y;
    uint8_t board_page, board_rank, store_status, name_asked;
    board_t board;
    prefs_t prefs;
    char player[24];

    /* the network party */
    uint8_t net_inited, net_joined, peer_count, last_peer_count;
    peer_t peer[MAX_PEERS];

    uint32_t clear_bonus, clear_shown;
    char band_top[48], band_bottom[48];
    nh_music_t music;
} v;

static game_t game;

/* ---- small helpers ----------------------------------------------------------- */

static int str_len(const char *s) {
    int n = 0;
    while (s[n]) ++n;
    return n;
}

static void str_copy(char *d, const char *s, int cap) {
    int i = 0;
    for (; s[i] && i < cap - 1; ++i) d[i] = s[i];
    d[i] = 0;
}

static int str_eq(const char *a, const char *b) {
    while (*a && *a == *b) { ++a; ++b; }
    return *a == *b;
}

/* unsigned to text, right-aligned in width with fill */
static void num_to(char *out, uint32_t n, int width, char fill) {
    char tmp[12];
    int k = 0;
    do {
        tmp[k++] = (char)('0' + n % 10u);
        n /= 10u;
    } while (n && k < 11);
    int pad = width - k;
    int i = 0;
    while (pad-- > 0) out[i++] = fill;
    while (k) out[i++] = tmp[--k];
    out[i] = 0;
}

static char *cat(char *d, const char *s) {
    while (*d) ++d;
    while (*s) *d++ = *s++;
    *d = 0;
    return d;
}

static void upper_name(char *s) {
    for (; *s; ++s) {
        if (*s >= 'a' && *s <= 'z') *s = (char)(*s - 32);
        if ((unsigned char)*s < 32 || (unsigned char)*s > 95) *s = '?';
    }
}

static uint32_t hash2(int x, int y) {
    uint32_t h = (uint32_t)x * 374761393u + (uint32_t)y * 668265263u;
    h = (h ^ (h >> 13)) * 1274126177u;
    return h ^ (h >> 16);
}

/* ---- palette ---------------------------------------------------------------- */

static void palette_fixed(void) {
    for (int i = 0; i < 16; ++i) prg32_palette_set((uint8_t)i, pal_fixed[i]);
    for (int i = 0; i < 128; ++i) prg32_palette_set((uint8_t)(128 + i), pal_sprites[i]);
}

static void palette_stage(int stage) {
    v.pal_stage = (uint8_t)stage;
    v.light = 0;
    for (int i = 0; i < 112; ++i) {
        v.palette[i] = pal_stages[stage * 112 + i];
        prg32_palette_set((uint8_t)(16 + i), v.palette[i]);
    }
}

/* the parlour, Mouseolia, the kitchen and the Christmas-tree Wood have flames */
#define STAGES_WITH_FIRE ((1u << 0) | (1u << 2) | (1u << 3) | (1u << 7))

/* water shimmer (112..127), twinkling lights (56..61), flames (44..46) */
static void palette_cycle(uint32_t tick) {
    if ((tick & 3u) == 0) {
        uint16_t first = v.palette[97];
        for (int i = 97; i < 111; ++i) v.palette[i] = v.palette[i + 1];
        v.palette[111] = first;
        for (int i = 97; i < 112; ++i) prg32_palette_set((uint8_t)(16 + i), v.palette[i]);
    }
    if ((tick & 7u) == 4) {
        uint16_t first = v.palette[40];
        for (int i = 40; i < 45; ++i) v.palette[i] = v.palette[i + 1];
        v.palette[45] = first;
        for (int i = 40; i < 46; ++i) prg32_palette_set((uint8_t)(16 + i), v.palette[i]);
    }
    /* flames of the backdrop props (prop entries 12..14) where a stage has fire */
    if ((tick % 3u) == 0 && ((STAGES_WITH_FIRE >> v.pal_stage) & 1u)) {
        uint16_t last = v.palette[30];
        v.palette[30] = v.palette[29];
        v.palette[29] = v.palette[28];
        v.palette[28] = last;
        for (int i = 28; i < 31; ++i) prg32_palette_set((uint8_t)(16 + i), v.palette[i]);
    }
}

static uint16_t mix565(uint16_t a, uint16_t b, int t) {     /* t: 0 is a, 16 is b */
    int r = (a >> 11) + ((b >> 11) - (a >> 11)) * t / 16;
    int g = ((a >> 5) & 63) + (((b >> 5) & 63) - ((a >> 5) & 63)) * t / 16;
    int c = (a & 31) + ((b & 31) - (a & 31)) * t / 16;
    return (uint16_t)((r << 11) | (g << 5) | c);
}

/* The light of the last battle: the sky, the castle and the trees darken from
 * phase to phase and glow red at the end; lightning whitens them for a moment.
 * Palette entries only, and only when the light changes. */
static void battle_light(void) {
    static const uint16_t tone[4] = {0x2006, 0x1806, 0x7800, 0xfe8c};
    static const uint8_t depth[4] = {4, 8, 8, 5};
    uint8_t key = 0;
    if (game.stage == NUM_STAGES - 1 && game.boss_lock && (v.app == APP_PLAY || v.app == APP_PAUSE)) {
        int pulse = game.phase == 2 ? (int)((game.tick >> 4) & 1u) : 0;
        key = (uint8_t)(1 + game.phase * 4 + pulse * 2 + (game.flash > 4 ? 1 : 0));
    }
    if (key == v.light) return;
    v.light = key;
    for (int i = 0; i < 40; ++i) {
        uint16_t c = pal_stages[v.pal_stage * 112 + i];
        if (key) {
            int ph = (key - 1) >> 2;
            c = mix565(c, tone[ph], depth[ph] + (((key - 1) & 2) ? 2 : 0));
            if ((key - 1) & 1) c = mix565(c, 0xffff, 9);
        }
        v.palette[i] = c;
        prg32_palette_set((uint8_t)(16 + i), c);
    }
}

/* ---- backgrounds ------------------------------------------------------------ */

enum { BG_NONE, BG_HILLS, BG_TREES, BG_HOUSES, BG_CASTLE, BG_WALL, BG_XMAS, BG_PANEL, BG_STONE };
#define SKY_STARS 1
#define SKY_MOON 2
#define SKY_SNOW 4
#define SKY_SPARKLE 8

/* parlour, cupboard, Mouseolia, kitchen, Nuremberg, rooftops, meadow, wood, the Lake of Almond Milk,
 * gingerbread, Bonbonstown, Chocolate-town, Confectionerbury */
static const uint8_t stage_far[NUM_STAGES] = {BG_WALL, BG_PANEL, BG_STONE, BG_STONE, BG_HOUSES, BG_HOUSES, BG_HILLS,
                                              BG_TREES, BG_HILLS, BG_HILLS, BG_HOUSES, BG_CASTLE, BG_CASTLE};
static const uint8_t stage_mid[NUM_STAGES] = {BG_XMAS, BG_NONE, BG_HILLS, BG_NONE, BG_HOUSES, BG_HOUSES, BG_HILLS,
                                              BG_TREES, BG_TREES, BG_HOUSES, BG_HILLS, BG_HOUSES, BG_TREES};
static const uint8_t stage_sky[NUM_STAGES] = {
    SKY_SNOW | SKY_STARS, SKY_SPARKLE, 0, 0, SKY_SNOW | SKY_STARS, SKY_STARS | SKY_MOON | SKY_SNOW,
    SKY_SPARKLE, SKY_STARS | SKY_SNOW, SKY_STARS | SKY_MOON, SKY_SPARKLE, SKY_SPARKLE, SKY_STARS,
    SKY_STARS | SKY_SPARKLE};

static int noise1(int x, int seed) {     /* smooth 0..255 over 64-px cells */
    int c = x >> 6, f = x & 63;
    int a = (int)(hash2(c, seed) & 255u), b = (int)(hash2(c + 1, seed) & 255u);
    int t = f * f * (192 - 2 * f) / 4096;   /* smoothstep in 0..64 */
    return a + (b - a) * t / 64;
}

/* the top row of a layer at world column wx; 200 = nothing there */
static int layer_top(int kind, int wx, int far) {
    switch (kind) {
    case BG_HILLS:
        return far ? 90 + noise1(wx, 3) / 6 : 130 + noise1(wx + 999, 5) / 5;
    case BG_TREES: {
        int period = far ? 28 : 44;
        int cell = (wx >= 0 ? wx : wx - period + 1) / period;
        int dx = wx - cell * period - period / 2;
        if (dx < 0) dx = -dx;
        int hgt = (far ? 70 : 100) + (int)(hash2(cell, far ? 11 : 13) % 40u);
        int base = far ? 150 : 185;
        int tier = (hgt - 0) / 3;
        int top = base - hgt;
        /* three tiers of branches */
        int y = top + dx * 3;
        int t2 = top + tier + (dx - period / 6) * 3;
        int t3 = top + 2 * tier + (dx - period / 4) * 3;
        if (t2 < y) y = t2 > top + tier ? t2 : (top + tier > y ? y : top + tier);
        if (t3 < y) y = t3 > top + 2 * tier ? t3 : y;
        if (dx <= 2) y = y < base ? y : base;   /* the trunk */
        return y < 0 ? 0 : (y > 199 ? 200 : y);
    }
    case BG_HOUSES: {
        int period = far ? 52 : 76;
        int cell = (wx >= 0 ? wx : wx - period + 1) / period;
        int dx = wx - cell * period;
        uint32_t h = hash2(cell, far ? 21 : 23);
        int wdt = period - 6 - (int)(h % 10u);
        if (dx >= wdt) return far ? 150 : 200;
        int roof = (far ? 70 : 96) + (int)((h >> 8) % 50u);
        int peak = wdt / 2;
        int d = dx - peak;
        if (d < 0) d = -d;
        if ((h >> 16) & 1u) roof = roof - (peak - d) / 2;   /* a gable */
        return roof;
    }
    case BG_CASTLE: {
        int c = (wx >= 0 ? wx : wx - 127) / 128;
        int dx = wx - c * 128;
        if (dx >= 40 && dx < 64) {     /* a tower with a pointed roof */
            int d = dx - 52;
            if (d < 0) d = -d;
            return 36 + d * 2;
        }
        int top = 84;
        if ((dx & 15) < 7) top -= 6;   /* crenels */
        return top;
    }
    case BG_WALL: case BG_PANEL: case BG_STONE:
        return 0;
    case BG_XMAS: {
        int c = (wx >= 0 ? wx : wx - 511) / 512;
        int dx = wx - c * 512 - 256;
        if (dx < 0) dx = -dx;
        if (dx > 110) return 200;     /* the clock and the fireplace stand here */
        int tier = dx / 3;
        int y = 30 + tier * 3 / 2 + ((dx * 4) % 40);
        if (y < 20 + dx) y = 20 + dx;
        if (dx < 8) y = 18 + dx;
        return y;
    }
    default:
        return 200;
    }
}

static void bg_prepare(int cam) {
    int far_scroll = cam / 4, mid_scroll = cam / 2;
    for (int x = 0; x < VIEW_W; ++x) {
        v.far_top[x] = (uint8_t)layer_top(v.far_kind, far_scroll + x, 1);
        int m = layer_top(v.mid_kind, mid_scroll + x, 0);
        v.mid_top[x] = (uint8_t)(m > 200 ? 200 : m);
    }
    /* the painted props of the stage that are in view, far ones first */
    v.bgp_n = 0;
    for (int layer = 0; layer < 2; ++layer) {
        for (int i = prop_start[v.pal_stage]; i < prop_start[v.pal_stage + 1]; ++i) {
            const uint16_t *pl = prop_place + i * 5;
            if ((pl[1] & 1u) != (unsigned)layer) continue;
            int id = pl[0], mirror = (pl[1] >> 1) & 1;
            int w = prop_w[id] * (mirror ? 2 : 1), period = pl[2];
            int scroll = layer ? mid_scroll : far_scroll;
            int sx0 = pl[3] - scroll;     /* the instance at k = 0; step to the first in view */
            while (sx0 > -w) sx0 -= period;
            while (sx0 + period <= -w) sx0 += period;
            for (int sx = sx0; sx < VIEW_W && v.bgp_n < MAX_BGP; sx += period) {
                if (sx + w <= 0) continue;
                bgp_t *b = &v.bgp[v.bgp_n++];
                b->x = (int16_t)sx;
                b->y = (int16_t)(pl[4] - prop_h[id]);
                b->prop = (uint8_t)id;
                b->mirror = (uint8_t)mirror;
                b->layer = (uint8_t)layer;
            }
        }
    }
}

/* props over the layers of one row: far props stay behind the middle layer */
static void props_row(int y) {
    uint8_t *L = v.line;
    for (int i = 0; i < v.bgp_n; ++i) {
        const bgp_t *b = &v.bgp[i];
        int id = b->prop, h = prop_h[id], sy = y - b->y;
        if (sy < 0 || sy >= h) continue;
        int pw = prop_w[id], w = b->mirror ? pw * 2 : pw;
        const uint8_t *row = prop_px + prop_off[id] + sy * (pw / 2);
        int x0 = b->x < 0 ? -b->x : 0, x1 = b->x + w > VIEW_W ? VIEW_W - b->x : w;
        for (int px = x0; px < x1; ++px) {
            int src = px < pw ? px : 2 * pw - 1 - px;
            uint8_t byte = row[src >> 1];
            int nib = (src & 1) ? (byte & 15) : (byte >> 4);
            if (!nib) continue;
            int x = b->x + px;
            if (!b->layer && y >= v.mid_top[x]) continue;
            L[x] = (uint8_t)(32 + nib);
        }
    }
}

static void bg_stage(int stage) {
    v.far_kind = stage_far[stage];
    v.mid_kind = stage_mid[stage];
    v.sky_flags = stage_sky[stage];
    for (int i = 0; i < 112 * 0 + 1; ++i) (void)i;
    for (int i = 0; i < 128; ++i) v.row_hash[i % VIEW_H] = 0;
    for (int i = 0; i < VIEW_H; ++i) v.row_hash[i] = 0;
}

static void bg_row(int y, int cam) {
    uint8_t *L = v.line;
    int skyf = y * 15 * 4 / 199;      /* 0..60, quarter steps of the 16-colour gradient */
    int base = skyf >> 2, frac = skyf & 3;
    static const uint8_t bayer[2][2] = {{0, 2}, {3, 1}};
    int far_scroll = cam / 4, mid_scroll = cam / 2;
    int far_wall = v.far_kind == BG_WALL || v.far_kind == BG_PANEL || v.far_kind == BG_STONE;
    for (int x = 0; x < VIEW_W; ++x) {
        uint8_t c;
        if (y >= v.mid_top[x]) {
            int d = y - v.mid_top[x];
            int wx = mid_scroll + x;
            c = (uint8_t)(52 + (d < 2 ? 3 : (d < 5 ? 2 : 1)));
            if (v.mid_kind == BG_HOUSES) {
                if (d >= 6 && ((wx % 76) % 12) < 6 && (y % 14) < 8 && (hash2(wx / 12, y / 14) & 3u) == 0)
                    c = (uint8_t)(56 + (hash2(wx / 12, y / 14) >> 5) % 2);
            } else if (v.mid_kind == BG_TREES || v.mid_kind == BG_XMAS) {
                if (d > 3 && (hash2(wx, y) % 53u) == 0) c = (uint8_t)(56 + (hash2(wx, y + 7) >> 4) % 6);
                else if (d > 3) c = 52 + ((d >> 3) & 1);
            } else if (v.mid_kind == BG_HILLS && d > 3 && (hash2(wx, y) % 37u) == 0) {
                c = 63 - 7 + (uint8_t)((hash2(wx, y) >> 7) % 4);
            }
        } else if (y >= v.far_top[x]) {
            int d = y - v.far_top[x];
            int wx = far_scroll + x;
            if (far_wall) {
                if (v.far_kind == BG_WALL) {
                    /* striped wallpaper with tiny dots, a dado rail, and windows */
                    int wcol = wx % 384;
                    if (wcol < 0) wcol += 384;
                    if (wcol >= 160 && wcol < 240 && y >= 24 && y < 110) {
                        if (wcol < 164 || wcol >= 236 || y < 28 || y >= 106 || wcol == 199 || wcol == 200 || y == 66) {
                            c = 51;
                        } else {
                            c = (uint8_t)(16 + base);
                            if ((hash2(wcol + (int)(game.tick / 3u), y - (int)(game.tick / 2u)) % 97u) == 0) c = 1;
                        }
                    } else if (y >= 140) {
                        c = (uint8_t)(y == 140 ? 51 : (((wx & 31) < 2) ? 48 : 49));
                    } else {
                        c = (uint8_t)(((wx >> 3) & 1) ? 49 : 48);
                        if (((wx + (y / 12) * 4) & 7) == 0 && (y % 12) == 3) c = 50;
                    }
                } else if (v.far_kind == BG_STONE) {
                    /* the kitchen's stone wall, with tall arched windows on the night */
                    int wcol = wx % 320;
                    if (wcol < 0) wcol += 320;
                    int ax = wcol - 200;
                    int arch = ax >= -18 && ax < 18 && y >= 26 && y < 112 &&
                               (y >= 44 || (ax * ax) < (y - 26) * 36);
                    if (arch) {
                        int frame = ax == -18 || ax == 17 || ax == 0 || y == 111 || y == 70;
                        c = (uint8_t)(frame ? 48 : 16 + (y - 26) / 6);
                        if (!frame && (hash2(wcol, y) % 61u) == 0) c = 1;
                    } else {
                        int row = y / 12, bx = (wx + (row & 1) * 14) % 28;
                        if (bx < 0) bx += 28;
                        uint32_t hh = hash2((wx + (row & 1) * 14) / 28, row);
                        c = (uint8_t)((y % 12) == 0 || bx == 0 ? 48 : ((y % 12) == 1 ? 51 : 49 + (hh & 1u)));
                        if (y >= 150) c = (uint8_t)(y == 150 ? 51 : 48);
                    }
                } else {
                    /* wooden panels of the cupboard */
                    int px = wx % 64;
                    if (px < 0) px += 64;
                    c = (uint8_t)(px < 2 || (y % 48) < 2 ? 48 : (px < 4 || (y % 48) < 4 ? 51 : 49));
                    if (px > 8 && px < 56 && (y % 48) > 8 && (y % 48) < 40) c = 50;
                }
            } else {
                c = (uint8_t)(48 + (d < 2 ? 3 : (d < 6 ? 2 : (d < 30 ? 1 : 0))));
                if (v.far_kind == BG_HOUSES && d > 4 && (wx % 52) % 9 < 4 && (y % 11) < 5 &&
                    (hash2(wx / 9, y / 11) % 5u) == 0)
                    c = 56;
                if (v.far_kind == BG_CASTLE && d > 6 && (wx % 16) == 7 && (y % 24) < 6) c = 57;
            }
        } else {
            int b = base + (frac > bayer[y & 1][x & 1] ? 1 : 0);
            c = (uint8_t)(16 + (b > 15 ? 15 : b));
            if ((v.sky_flags & SKY_STARS) && y < 110) {
                uint32_t h = hash2(x + cam / 16, y);
                if ((h % 300u) == 0) c = (uint8_t)(((h >> 9) + game.tick / 8u) % 3u == 0 ? 60 : 1);
            }
            if ((v.sky_flags & SKY_SPARKLE) && (hash2(x + cam / 8, y) % 700u) == 0) c = 1;
        }
        L[x] = c;
    }
    if (v.sky_flags & SKY_MOON) {
        int dy = y - 40;
        if (dy > -15 && dy < 15) {
            for (int x = 240; x < 272; ++x) {
                int dx = x - 256;
                int d2 = dx * dx + dy * dy;
                if (d2 < 196 && L[x] < 48) L[x] = (uint8_t)(d2 < 160 ? ((dx + 4) * (dx + 4) + (dy - 3) * (dy - 3) < 30 ? 59 : 62) : 61);
            }
        }
    }
}

/* ---- tiles and sprites -------------------------------------------------------- */

static void tiles_row(int y, int cam) {
    int wy = y + CAM_Y + v.shake_y;
    int ty = wy >> 4, ry = wy & 15;
    if (ty >= 13) return;
    int theme = stage_theme[game.stage];
    int tx0 = cam >> 4, sx0 = -(cam & 15);
    for (int k = 0; k <= 20; ++k) {
        int tx = tx0 + k;
        if (tx < 0 || tx >= game.width) continue;
        int t = game.map[ty][tx];
        if (!t) continue;
        int gt = theme * 16 + t;
        const uint8_t *row = tile_px + gt * 128 + ry * 8;
        int base = 64 + (tile_info[gt] >> 6) * 16;
        int sx = sx0 + k * 16;
        for (int i = 0; i < 8; ++i) {
            uint8_t b = row[i];
            int x = sx + i * 2;
            if (b >> 4) {
                if ((unsigned)x < VIEW_W) v.line[x] = (uint8_t)(base + (b >> 4));
            }
            if (b & 15) {
                if ((unsigned)(x + 1) < VIEW_W) v.line[x + 1] = (uint8_t)(base + (b & 15));
            }
        }
    }
}

static void spr_add(int frame, int x, int y, int flip, int mode, int scale) {
    if (v.spr_count >= MAX_SPR) return;
    if (x > VIEW_W || y > VIEW_H || x + spr_w[frame] * scale < 0 || y + spr_h[frame] * scale < 0) return;
    spr_t *s = &v.spr[v.spr_count++];
    s->x = (int16_t)x;
    s->y = (int16_t)y;
    s->frame = (uint8_t)frame;
    s->flip = (uint8_t)flip;
    s->mode = (uint8_t)mode;
    s->scale = (uint8_t)scale;
}

static void sprites_row(int y) {
    for (int i = 0; i < v.spr_count; ++i) {
        const spr_t *s = &v.spr[i];
        int w = spr_w[s->frame], h = spr_h[s->frame], sc = s->scale;
        int sy = y - s->y;
        if (sy < 0 || sy >= h * sc) continue;
        sy /= sc;
        const uint8_t *row = spr_px + spr_off[s->frame] + sy * (w / 2);
        int base = spr_pal[s->frame];
        for (int px = 0; px < w; ++px) {
            uint8_t b = row[px >> 1];
            int nib = (px & 1) ? (b & 15) : (b >> 4);
            if (!nib) continue;
            int col = s->flip ? (w - 1 - px) : px;
            uint8_t c = (uint8_t)(base + nib);
            if (s->mode == 1) c = C_WHITE;
            for (int k = 0; k < sc; ++k) {
                int x = s->x + col * sc + k;
                if ((unsigned)x >= VIEW_W) continue;
                if (s->mode == 2 && ((x + y) & 1)) continue;
                v.line[x] = c;
            }
        }
    }
}

static void snow_row(int y) {
    if (!(v.sky_flags & SKY_SNOW)) return;
    for (int i = 0; i < SNOW_N; ++i) {
        int sy = v.snow_y[i] >> 4;
        if (sy == y || (v.snow_s[i] > 2 && sy + 1 == y)) {
            int x = v.snow_x[i] >> 4;
            if ((unsigned)x < VIEW_W) v.line[x] = C_WHITE;
            if (v.snow_s[i] > 2 && (unsigned)(x + 1) < VIEW_W) v.line[x + 1] = 8;
        }
    }
}

static void snow_tick(void) {
    for (int i = 0; i < SNOW_N; ++i) {
        v.snow_y[i] = (int16_t)(v.snow_y[i] + v.snow_s[i] * 4 + 4);
        v.snow_x[i] = (int16_t)(v.snow_x[i] + (int)((game.tick + (uint32_t)i * 7u) % 32u < 16 ? 5 : -5) - 2);
        if (v.snow_y[i] >= VIEW_H * 16) {
            v.snow_y[i] = 0;
            v.snow_x[i] = (int16_t)(hash2(i, (int)game.tick) % (VIEW_W * 16u));
        }
        if (v.snow_x[i] < 0) v.snow_x[i] = (int16_t)(v.snow_x[i] + VIEW_W * 16);
        if (v.snow_x[i] >= VIEW_W * 16) v.snow_x[i] = (int16_t)(v.snow_x[i] - VIEW_W * 16);
    }
}

/* ---- text ------------------------------------------------------------------- */

static void text_add(int x, int y, const char *s, int color, int scale, int ramp) {
    if (v.text_count >= MAX_TEXT) return;
    text_t *t = &v.text[v.text_count++];
    t->x = (int16_t)x;
    t->y = (int16_t)y;
    t->color = (uint8_t)color;
    t->scale = (uint8_t)scale;
    t->ramp = (uint8_t)ramp;
    str_copy(t->s, s, 40);
    t->len = (uint8_t)str_len(t->s);
}

static void text_center(int y, const char *s, int color, int scale, int ramp) {
    text_add((VIEW_W - str_len(s) * 8 * scale) / 2, y, s, color, scale, ramp);
}

static int glyph_bits(char ch, int row) {
    int c = (unsigned char)ch;
    if (c >= 'a' && c <= 'z') c -= 32;
    if (c < 32 || c > 95) c = '?';
    if (row < 0 || row > 7) return 0;
    return font8[(c - 32) * 8 + row];
}

static void text_row(int y) {
    for (int i = 0; i < v.text_count; ++i) {
        const text_t *t = &v.text[i];
        int sc = t->scale;
        int r = y - t->y;
        if (r < 0 || r > 8 * sc) continue;
        int gr = r / sc, sr = (r - sc) / sc;   /* glyph row, shadow row */
        if (r < sc) sr = -1;
        uint8_t col = t->color;
        if (t->ramp) col = (uint8_t)(t->color + (r * 15) / (8 * sc));
        for (int k = 0; k < t->len; ++k) {
            int ink = glyph_bits(t->s[k], gr);
            int sh = glyph_bits(t->s[k], sr);
            int x0 = t->x + k * 8 * sc;
            for (int b = 0; b < 8; ++b) {
                for (int q = 0; q < sc; ++q) {
                    int x = x0 + b * sc + q;
                    if ((unsigned)x >= VIEW_W) continue;
                    if (ink & (0x80 >> b)) v.line[x] = col;
                    else if (sh & (0x80 >> b)) v.line[x] = C_SHADOW;
                    else if (q == 0 && b > 0 && (glyph_bits(t->s[k], gr) & (0x80 >> (b - 1))) && sc == 1) {
                        /* a pixel of shadow to the right of each stroke, for contrast */
                        if (!(ink & (0x80 >> b))) v.line[x] = C_SHADOW;
                    }
                }
            }
        }
    }
}

/* ---- presenting a row ----------------------------------------------------------- */

static void send_row(int y) {
    const uint8_t *L = v.line;
    uint32_t h = 2166136261u;
    for (int x = 0; x < VIEW_W; ++x) h = (h ^ L[x]) * 16777619u;
    if (h == v.row_hash[y] && h != 0) return;
    v.row_hash[y] = h;
    int x = 0;
    while (x < VIEW_W) {
        int s = x;
        uint8_t c = L[x];
        while (x < VIEW_W && L[x] == c) ++x;
        prg32_gfx_rect_indexed(s, y, x - s, 1, c);
    }
}

/* panel: a darker band behind text, for menus and cards */
static void dim_row(int y, int y0, int y1, int x0, int x1) {
    if (y < y0 || y >= y1) return;
    for (int x = x0; x < x1; ++x) {
        uint8_t c = v.line[x];
        v.line[x] = (y == y0 || y == y1 - 1 || x == x0 || x == x1 - 1) ? C_GOLDD : ((c & 1) ? C_SHADOW : C_BLACK);
    }
}

typedef struct { int y0, y1, x0, x1; } panel_t;
static panel_t panel;

static void render(int cam, int with_tiles) {
    bg_prepare(cam);
    for (int y = 0; y < VIEW_H; ++y) {
        bg_row(y, cam);
        props_row(y);
        if (with_tiles) tiles_row(y, cam);
        sprites_row(y);
        snow_row(y);
        if (panel.y1 > panel.y0) dim_row(y, panel.y0, panel.y1, panel.x0, panel.x1);
        text_row(y);
        send_row(y);
    }
}

/* ---- saves: the local hall of fame and the preferences -------------------------- */

static int has_feature(uint32_t bit) {
    (void)bit;
    return 1;
}

static void prefs_load(void) {
    prefs_t p;
    v.prefs.magic = SAVE_SCHEMA;
    v.prefs.hero = HERO_NUT;
    v.prefs.party = 0;
    v.prefs.sound = 0;
    v.prefs.max_stage = 0;
    if (has_feature(PRG32_FEATURE_SAVES) && prg32_save_read(SAVE_PREFS, &p, sizeof p) == (int)sizeof p &&
        p.magic == SAVE_SCHEMA) {
        v.prefs = p;
        if (v.prefs.max_stage >= NUM_STAGES) v.prefs.max_stage = NUM_STAGES - 1;
        if (v.prefs.hero > 1) v.prefs.hero = 0;
    }
    board_t b;
    v.board.magic = SAVE_SCHEMA;
    v.board.count = 0;
    if (prg32_save_read(SAVE_BOARD, &b, sizeof b) == (int)sizeof b && b.magic == SAVE_SCHEMA && b.count <= BOARD_N)
        v.board = b;
}

static void prefs_save(void) {
    prg32_save_write(SAVE_PREFS, SAVE_SCHEMA, &v.prefs, sizeof v.prefs);
}

static void player_name(void) {
    char buf[24];
    buf[0] = 0;
    if (prg32_score_player_get(buf, sizeof buf) != 0 || !buf[0]) str_copy(buf, "MARY", sizeof buf);
    upper_name(buf);
    buf[10] = 0;
    str_copy(v.player, buf, sizeof v.player);
}

/* Insert a score into the local board; returns its rank or -1. */
static int board_insert(uint32_t score, int stage, int hero) {
    if (score == 0) return -1;
    int n = (int)v.board.count, pos = n;
    while (pos > 0 && v.board.e[pos - 1].score < score) --pos;
    if (pos >= BOARD_N) return -1;
    if (n < BOARD_N) ++n;
    for (int i = n - 1; i > pos; --i) v.board.e[i] = v.board.e[i - 1];
    board_entry_t *e = &v.board.e[pos];
    memset(e, 0, sizeof *e);
    str_copy(e->name, v.player, sizeof e->name);
    e->score = score;
    e->stage = (uint8_t)stage;
    e->hero = (uint8_t)hero;
    e->party = v.net_joined;
    v.board.count = (uint32_t)n;
    v.board.magic = SAVE_SCHEMA;
    prg32_save_write(SAVE_BOARD, SAVE_SCHEMA, &v.board, sizeof v.board);
    return pos;
}

/* The score goes to the local board, to the firmware's own scoreboard (kept
 * in flash, top five) and, through it, to the Cartridge Store's remote
 * leaderboard when a Store is configured. */
static void submit_score(void) {
    if (game.demo || game.score == 0) return;
    v.board_rank = (uint8_t)(board_insert(game.score, game.stage, game.hero.hero) + 1);
    prg32_score_submit_current_player(SCORE_GAME, game.score);
    v.store_status = prg32_score_sync_remote() == 0 ? 1 : 2;
    v.prefs.games++;
    if (game.score > v.prefs.best) v.prefs.best = game.score;
    prefs_save();
}

/* ---- the network party ------------------------------------------------------------ */

static void net_join(void) {
    if (v.net_joined) return;
    if (!v.net_inited) {
        prg32_multiplayer_init();
        v.net_inited = 1;
    }
    v.net_joined = prg32_multiplayer_available() && prg32_multiplayer_join(NET_SIGNATURE, PRG32_MP_FLAG_ENABLE) == 0;
}

static void net_leave(void) {
    if (v.net_joined) prg32_multiplayer_leave();
    v.net_joined = 0;
    v.peer_count = 0;
}

static int hero_frame_index(void);

static void net_tick(void) {
    if (!v.net_joined) return;
    const hero_t *h = &game.hero;
    int px = (int)(h->x >> FP), py = (int)(h->y >> FP);
    uint16_t sprite = (uint16_t)((h->hero << 15) | ((game.stage & 7u) << 12) | ((hero_frame_index() & 15) << 8) |
                                 (h->dir << 7) | ((game.stage & 8u) ? 8u : 0u) | (h->dead ? 1u : 0u) |
                                 (h->invinc ? 2u : 0u) | (v.app == APP_PLAY ? 4u : 0u));
    uint32_t s10 = game.score / 10u;
    prg32_multiplayer_set_local_state((int16_t)px, (int16_t)py, sprite, (uint16_t)(s10 > 65535u ? 65535u : s10));
    prg32_multiplayer_set_input(v.prev_in & 0x3fu);
    prg32_multiplayer_tick();
    uint32_t me = prg32_multiplayer_local_player_id();
    int n = prg32_multiplayer_get_peer_count();
    int k = 0;
    for (int i = 0; i < n && k < MAX_PEERS; ++i) {
        prg32_player_state_t st;
        if (prg32_multiplayer_get_peer(i, &st) != 0 || st.player_id == 0 || st.player_id == me) continue;
        peer_t *p = &v.peer[k++];
        p->id = st.player_id;
        p->x = st.x;
        p->y = st.y;
        p->hero = (uint8_t)(st.sprite >> 15);
        p->stage = (uint8_t)(((st.sprite >> 12) & 7u) | (st.sprite & 8u));
        p->frame = (uint8_t)((st.sprite >> 8) & 15u);
        p->flip = (uint8_t)((st.sprite >> 7) & 1u);
        p->state = (uint8_t)(st.sprite & 7u);
        p->score = (uint32_t)st.flags * 10u;
        p->active = 1;
    }
    v.peer_count = (uint8_t)k;
    if (v.peer_count > v.last_peer_count) nh_sfx(&v.music, SFX_PEER, 0);
    v.last_peer_count = v.peer_count;
    /* carolling: a friend near you in the same stage doubles every point */
    game.carol = 0;
    for (int i = 0; i < v.peer_count; ++i) {
        const peer_t *p = &v.peer[i];
        int d = p->x - px;
        if (p->stage == game.stage && (p->state & 4u) && d > -96 && d < 96) game.carol = 1;
    }
}

/* ---- sound for the events of a tick -------------------------------------------------- */

static int pan_of(int32_t x_fp) {
    int sx = (int)(x_fp >> FP) - (int)game.cam_x;
    return (sx - 160) * 48 / 160;
}

static void music_for(int song);

static void play_events(uint32_t ev) {
    nh_music_t *m = &v.music;
    int pan = pan_of(game.hero.x);
    if (ev & EV_DIE) nh_sfx(m, SFX_DIE, pan);
    else if (ev & EV_HURT) nh_sfx(m, SFX_HURT, pan);
    if (ev & EV_BOSSDOWN) nh_sfx(m, SFX_BOSSDOWN, 0);
    else if (ev & EV_BOSSHIT) nh_sfx(m, game.stage == NUM_STAGES - 1 ? SFX_BOSSHIT : SFX_SQUEAL, 0);
    if (ev & EV_ROAR) nh_sfx(m, SFX_ROAR, 0);
    if (ev & EV_QUAKE) nh_sfx(m, SFX_QUAKE, 0);
    if (ev & EV_CROWN) nh_sfx(m, SFX_CROWN, 0);
    if (ev & EV_CHARGE) nh_sfx(m, SFX_CHARGE, pan);
    if (ev & EV_1UP) nh_sfx(m, SFX_ONEUP, pan);
    else if (ev & EV_GOLD) nh_sfx(m, SFX_GOLD, pan);
    else if (ev & EV_PLUM) nh_sfx(m, SFX_PLUM, pan);
    else if (ev & EV_CHECK) nh_sfx(m, SFX_CHECK, pan);
    else if (ev & EV_BOX) nh_sfx(m, SFX_BOX, pan);
    else if (ev & EV_NUT) nh_sfx(m, SFX_NUT, pan);
    if (ev & EV_STOMP) nh_sfx(m, SFX_STOMP, pan);
    else if (ev & EV_KILL) nh_sfx(m, SFX_KILL, pan);
    else if (ev & EV_SLASH) nh_sfx(m, SFX_SLASH, pan);
    if (ev & EV_DOUBLE) nh_sfx(m, SFX_DOUBLE, pan);
    else if (ev & EV_JUMP) nh_sfx(m, SFX_JUMP, pan);
    if (ev & EV_THROW) nh_sfx(m, SFX_THROW, pan);
    if (ev & EV_SPLASH) nh_sfx(m, SFX_SPLASH, pan);
    if (ev & EV_LAND) nh_sfx(m, SFX_LAND, pan);
    if (ev & EV_BOSS) music_for(game.stage == NUM_STAGES - 1 ? SONG_KING : SONG_BOSS);
}

static int stage_song(int stage) {
    static const uint8_t song[NUM_STAGES] = {SONG_PARLOUR, SONG_PARLOUR, SONG_MOUSEOLIA, SONG_HARDNUT,
                                             SONG_NUREMBERG, SONG_ROOFTOPS, SONG_MEADOW, SONG_WOOD,
                                             SONG_LAKE, SONG_TREPAK, SONG_BONBON, SONG_SIEGE, SONG_BONBON};
    return song[stage];
}

static void music_for(int song) {
    if (v.prefs.sound == 1) {
        nh_music_stop(&v.music);
        return;
    }
    nh_music_play(&v.music, song);
}

/* ---- the scenes -------------------------------------------------------------------- */

static const char card_text[NUM_STAGES][4][40] = {
    {"CHAPTER I: CHRISTMAS EVE", "AT MIDNIGHT THE GILT OWL DROPS ITS", "WINGS, AND THE MICE POUR OUT OF",
     "THE FLOOR. GUARD MARY'S PRESENTS!"},
    {"CHAPTER II: THE GLASS CUPBOARD", "THE SEVEN-HEADED MOUSE KING LEADS", "HIS ARMY UP THE SHELVES OF TOYS.",
     "BEWARE THE MOUSE CAVALRY!"},
    {"CHAPTER III: MOUSEOLIA", "BEHIND THE SKIRTING BOARD LIES THE", "KINGDOM OF THE MICE, AND THE LARDER",
     "THEY STOLE. TREAD SOFTLY!"},
    {"CHAPTER IV: THE HARD NUT", "GODFATHER DROSSELMEIER TELLS HOW", "DAME MOUSERINKS ATE THE KING'S BACON.",
     "BEAT HER IN THE ROYAL KITCHEN!"},
    {"CHAPTER V: NUREMBERG MARKET", "FIFTEEN YEARS THEY SOUGHT THE NUT", "CRACKATOOK, AND IT WAS AT HOME, IN A",
     "TOY SHOP OF THE CHRISTMAS MARKET!"},
    {"INTERLUDE: MURR'S ROOFTOPS", "MURR, THE EDUCATED TOM-CAT, AUTHOR OF", "'ON MOUSE-TRAPS', KNOWS EVERY ROOF.",
     "RUN TO MIESMIES BY MOONLIGHT!"},
    {"CHAPTER VI: SUGAR-CANDY MEADOW", "UP THE SLEEVE OF THE FUR CLOAK LIES", "THE KINGDOM OF THE DOLLS.",
     "ON TO THE ALMOND AND RAISIN GATE!"},
    {"CHAPTER VII: CHRISTMAS-TREE WOOD", "GOLD AND SILVER FRUIT HANG HERE, AND", "THE LITTLE LAMPS HOP AND DANCE.",
     "FOLLOW THE ORANGE BROOK!"},
    {"CHAPTER VIII: LAKE OF ALMOND MILK", "THE MOON SHINES ON THE WHITE LAKE", "AND THE SWANS SING AS THEY GLIDE.",
     "STEP ABOARD, AND MIND THE MILK!"},
    {"CHAPTER IX: GINGERBREAD TOWN", "ON THE ORANGE BROOK THE HONEST", "GINGERBREAD FOLK ARE UNDER SIEGE.",
     "DRIVE OUT THE MICE!"},
    {"CHAPTER X: BONBONSTOWN", "THE FLY-SULTAN'S ARMY BESIEGES THE", "TOWN ON THE LEMONADE STREAM.",
     "RIDE THE BONBONS ACROSS!"},
    {"CHAPTER XI: CHOCOLATE-TOWN", "THE MOUSE KING'S WHOLE ARMY IS AT THE", "GATES, AND THE SKY IS RED WITH FIRES.",
     "BREAK THE SIEGE!"},
    {"CHAPTER XII: CONFECTIONERBURY", "SAIL THE ROSE LAKE ON THE SWANS. AT", "THE MARZIPAN CASTLE THE MOUSE KING",
     "WAITS WITH SEVEN CROWNS. ON GUARD!"},
};

/* who waits at the end of each chapter, and who joins the hero on its card */
static int exit_frame(int stage) {
    return stage == 3 ? SPR_PIRLIPAT : (stage == 4 ? SPR_DROSS : (stage == 5 ? SPR_MIES : SPR_MARY));
}
static const uint8_t card_guest[NUM_STAGES] = {SPR_DROSS, SPR_KING, SPR_MOUSE, SPR_QUEEN, SPR_DROSS, SPR_MIES,
                                               SPR_MARY, SPR_MARY, SPR_SWAN, SPR_CAVALRY, SPR_FLY, SPR_CAVALRY,
                                               SPR_KING};

static void go(int app) {
    v.app = (uint8_t)app;
    v.app_tick = 0;
    panel.y0 = panel.y1 = 0;
    for (int i = 0; i < VIEW_H; ++i) v.row_hash[i] = 0;
}

static void begin_stage(int stage) {
    palette_stage(stage);
    bg_stage(stage);
    v.card_stage = (uint8_t)stage;
    go(APP_CARD);
    music_for(SONG_CLEAR);
    nh_music_stop(&v.music);
    if (stage == 0) nh_sfx(&v.music, SFX_CHIME, 0);   /* the clock strikes midnight */
}

static void start_play_stage(void) {
    nh_start_stage(&game, v.card_stage);
    go(APP_PLAY);
    music_for(stage_song(game.stage));
}

static void new_game(int demo, int stage) {
    game.demo = (uint8_t)demo;
    v.demo = (uint8_t)demo;
    nh_new_game(&game, demo ? (stage & 1) : v.prefs.hero, stage);
    game.demo = (uint8_t)demo;
    if (!demo && v.prefs.party) net_join();
    if (demo && stage == NUM_STAGES - 1) {
        /* the attract demo of the last chapter goes straight to the Mouse King */
        int placed = 0;
        game.tick = 100;    /* the battle's dice: the same half minute every time */
        for (int tx = ((int)game.width * TILE - VIEW_W - 110) / TILE; tx < game.width && !placed; ++tx) {
            int px = tx * TILE;      /* the first firm ground before the arena */
            for (int ty = 1; ty < LEVEL_H; ++ty) {
                if ((nh_flags(&game, tx, ty) & TF_SOLID) && !(nh_flags(&game, tx, ty - 1) & TF_SOLID)) {
                    nh_hero_place(&game, (int32_t)px * (1 << FP), (int32_t)(ty * TILE - game.hero.h) * (1 << FP));
                    game.hero.hurt = 0;
                    game.cam_x = px - 100;
                    placed = 1;
                    break;
                }
            }
        }
    }
    if (demo) {
        palette_stage(stage);
        bg_stage(stage);
        go(APP_PLAY);
        music_for(stage_song(stage));
    } else {
        begin_stage(stage);
    }
}

static void to_title(void) {
    if (v.demo) {
        v.demo = 0;
        game.demo = 0;
    }
    palette_stage(0);
    bg_stage(0);
    nh_start_stage(&game, 0);
    go(APP_TITLE);
    music_for(SONG_TITLE);
    v.idle = 0;
}

/* ---- per-frame sprites of the play scene ------------------------------------------ */

static int hero_frame_index(void) {
    const hero_t *h = &game.hero;
    if (h->dead) return 7;
    if (h->attack > 0) {
        if (h->hero == HERO_NUT) return h->attack > 7 ? 5 : 6;
        return h->on_ground ? 5 : 6;
    }
    if (h->hurt > 30) return 7;
    if (!h->on_ground) return 4;
    if (h->vx == 0) return 0;
    return 1 + (h->walk / 120u) % 3u;
}

static void hero_sprite_xy(int hero, int hx, int hy, int w, int h, int *sx, int *sy) {
    if (hero == HERO_NUT) {
        *sx = hx + w / 2 - 12;
        *sy = hy + h - 24;
    } else {
        *sx = hx + w / 2 - 12;
        *sy = hy + h - 16;
    }
}

static void add_play_sprites(void) {
    int cam = (int)game.cam_x + v.shake_x;
    int oy = -CAM_Y - v.shake_y;
    /* movers and items first, then the mice, then the hero */
    for (int pass = 0; pass < 2; ++pass) {
        for (int i = 0; i < MAX_ENT; ++i) {
            const ent_t *e = &game.e[i];
            if (e->type == ET_NONE) continue;
            int ex = (int)(e->x >> FP) - cam, ey = (int)(e->y >> FP) + oy;
            int enemy = nh_is_enemy(e->type);
            if ((pass == 0) == enemy) continue;
            int bob = ((game.tick + (uint32_t)i * 5u) / 6u) % 4u == 1 ? -1 : (((game.tick + (uint32_t)i * 5u) / 6u) % 4u == 3 ? 1 : 0);
            switch (e->type) {
            case ET_MOUSE: case ET_HOPPER:
                spr_add(SPR_MOUSE + ((e->anim / 6) & 1), ex - 2, ey - 3, e->dir, e->state == 3 ? 1 : 0, 1);
                break;
            case ET_GRENADIER:
                spr_add(SPR_MOUSE + (e->state == 1 ? 3 : 2), ex - 2, ey - 3, e->dir, e->state == 3 ? 1 : 0, 1);
                break;
            case ET_CAVALRY:
                spr_add(SPR_CAVALRY + ((e->anim / (e->state == 1 ? 2 : 5)) & 1), ex - 4, ey - 6, e->dir,
                        e->state == 3 ? 1 : 0, 1);
                break;
            case ET_QUEEN: {
                int flash = e->state == 2 && (e->timer & 2);
                int fr = e->state == 2 ? 2 : (e->vy ? 1 : ((e->anim / 10) & 1));
                spr_add(SPR_QUEEN + fr, ex - 4, ey - 4, e->dir, flash, 1);
                break;
            }
            case ET_FLY:
                spr_add(SPR_FLY + ((e->anim / 2) & 1), ex - 2, ey - 2, !e->dir, 0, 1);
                break;
            case ET_KING: {
                int flash = (e->state == KS_STRUCK || e->state == KS_DYING) && (e->timer & 2);
                int fr = (e->anim / (e->state == KS_CHARGE ? 3 : 8)) & 1;
                if (e->state == KS_STRUCK || e->state == KS_DAZED || e->state == KS_DYING) fr = 2;
                if (e->state == KS_ROAR || e->state == KS_AIM || e->state == KS_LEAP) fr = 3;
                int kx = ex - 12, ky = ey - 8;
                if (e->state == KS_AIM) kx += (e->timer & 2) ? 1 : -1;      /* he trembles before a charge */
                spr_add(SPR_KING + fr, kx, ky, e->dir, flash, 1);
                /* the crowns still on: one for every two blows he can take */
                for (int k = 0; k < (game.boss_hp + 1) / 2 && k < 7; ++k) {
                    int cx = e->dir ? kx + 63 - king_head_x[k] - 3 : kx + king_head_x[k] - 3;
                    spr_add(SPR_CROWN, cx, ky + king_head_y[k] - 8 + (fr == 2 ? 2 + (k & 1) * 2 : 0), 0, 0, 1);
                }
                if (e->state == KS_DAZED)       /* stars around the heads */
                    for (int k = 0; k < 3; ++k)
                        spr_add(SPR_FX + (e->anim / 3 + k) % 3, kx + 8 + (e->anim * 2 + k * 18) % 48, ky - 6 + k * 2, 0, 0, 1);
                break;
            }
            case ET_WAVE:
                spr_add(SPR_BOSS + ((e->anim >> 1) & 1), ex - 1, ey - 3, e->dir, 0, 1);
                break;
            case ET_DEBRIS:
                if (e->timer > 0) {
                    if (e->timer & 4) spr_add(SPR_FX + 2, ex + 2, 10, 0, 0, 1);
                } else {
                    spr_add(SPR_BOSS + 2, ex - 1, ey - 1, (e->anim >> 2) & 1, 0, 1);
                }
                break;
            case ET_SLIPPER:
                spr_add(SPR_BOSS + 3, ex, ey, (e->anim >> 1) & 1, 0, 1);
                break;
            case ET_WALNUT:
                spr_add(SPR_ITEM + 0, ex, ey + bob, 0, 0, 1);
                break;
            case ET_GOLDNUT:
                spr_add(SPR_ITEM + 1, ex, ey + bob, 0, (game.tick & 8u) ? 0 : 0, 1);
                if ((game.tick & 15u) < 4) spr_add(SPR_FX + 2, ex + 6, ey - 2, 0, 0, 1);
                break;
            case ET_PLUM:
                spr_add(SPR_ITEM + 2, ex, ey + bob, 0, 0, 1);
                break;
            case ET_CANDLE:
                spr_add(SPR_ITEM + 3 + (e->state ? 1 : 0), ex - 1, ey, (e->state && (game.tick & 4u)) ? 1 : 0, 0, 1);
                break;
            case ET_CHEESE:
                spr_add(SPR_ITEM + 5, ex, ey, 0, 0, 1);
                break;
            case ET_RAFT: case ET_LIFT:
                spr_add(SPR_RAFT, ex, ey - 1, 0, 0, 1);
                break;
            case ET_SWAN:
                spr_add(SPR_SWAN, ex, ey - 9, 0, 0, 1);
                break;
            case ET_EXIT:
                spr_add(exit_frame(game.stage), ex - 1, ey + 24 - spr_h[exit_frame(game.stage)], 1, 0, 1);
                if ((game.tick & 31u) < 10) spr_add(SPR_FX + 2, ex + 12, ey - 6, 0, 0, 1);
                break;
            case ET_CROWN:
                spr_add(SPR_CROWN, ex, ey, (e->anim / 4) & 1, 0, 1);
                break;
            case ET_POPNUT:
                spr_add(SPR_ITEM + 0, ex, ey, 0, 0, 1);
                break;
            case ET_PUFF:
                spr_add(SPR_FX + 6 + (12 - e->timer) / 4, ex - 2, ey, 0, 0, 1);
                break;
            case ET_SPARK:
                spr_add(SPR_FX + (12 - e->timer) / 4, ex + 2, ey + 2, 0, 0, 1);
                break;
            default:
                break;
            }
        }
    }
    /* Mary on the right ledge, from the last phase of the battle */
    if (game.boss_lock && game.stage == NUM_STAGES - 1 && game.phase >= 2)
        spr_add(SPR_MARY, (game.width - 6) * TILE - cam, 7 * TILE + oy - spr_h[SPR_MARY], 1, 0, 1);
    /* friends in the network party, in the same stage */
    for (int i = 0; i < v.peer_count; ++i) {
        const peer_t *p = &v.peer[i];
        if (p->stage != game.stage) continue;
        int w = p->hero == HERO_NUT ? 10 : 14, hh = p->hero == HERO_NUT ? 21 : 12;
        int sx, sy;
        hero_sprite_xy(p->hero, p->x - cam, p->y + oy, w, hh, &sx, &sy);
        spr_add((p->hero ? SPR_MURR : SPR_NUT) + (p->frame & 7), sx, sy, p->flip, 2, 1);
    }
    const hero_t *h = &game.hero;
    int sx, sy;
    hero_sprite_xy(h->hero, (int)(h->x >> FP) - cam, (int)(h->y >> FP) + oy, h->w, h->h, &sx, &sy);
    int blink = (h->hurt > 0 && (game.tick & 2u)) && !h->dead;
    int mode = h->invinc > 0 && (game.tick & 2u) ? 1 : 0;
    if (!blink) spr_add((h->hero ? SPR_MURR : SPR_NUT) + hero_frame_index(), sx, sy, h->dir, mode, 1);
    if (h->invinc > 0 && (game.tick & 3u) == 0)
        spr_add(SPR_FX + (game.tick / 4u) % 3u, sx + (int)(hash2((int)game.tick, 1) % 20u), sy + (int)(hash2((int)game.tick, 2) % 20u), 0, 0, 1);
}

static void add_hud(void) {
    char buf[40], n[12];
    const hero_t *h = &game.hero;
    for (int i = 0; i < 3; ++i) spr_add(SPR_FX + (i < h->hearts ? 3 : 4), 4 + i * 9, 3, 0, 0, 1);
    spr_add(SPR_ITEM + 0, 34, 1, 0, 0, 1);
    num_to(n, game.nuts, 3, '0');
    text_add(48, 3, n, C_GOLD, 1, 0);
    buf[0] = 0;
    num_to(n, game.score, 7, '0');
    cat(buf, n);
    text_add(124, 3, buf, C_WHITE, 1, 0);
    spr_add(SPR_ICON + (h->hero ? 1 : 0), 268, 3, 0, 0, 1);
    buf[0] = 'X';
    num_to(buf + 1, game.lives, 1, '0');
    text_add(278, 3, buf, C_WHITE, 1, 0);
    if (game.carol && (game.tick & 16u)) text_add(196, 3, "CAROL X2", C_GREEN, 1, 0);
    if (v.demo) {
        if ((game.tick / 20u) & 1u) text_center(186, "PRESS A TO PLAY", C_GOLD, 1, 0);
        if (!game.boss_lock) text_center(16, card_text[game.stage][0], C_CREAM, 1, 0);
    }
    if (game.boss_lock && game.boss_hp > 0) {
        int king = game.stage == NUM_STAGES - 1;
        text_add(king ? 84 : 52, 16, king ? "MOUSE KING" : "DAME MOUSERINKS", C_RED, 1, 0);
        if (king) {     /* seven crowns: a cracked one blinks, a lost one leaves its ghost */
            for (int k = 0; k < 7; ++k)
                spr_add(SPR_CROWN, 184 + k * 9, 17, 0, k * 2 + 1 == game.boss_hp ? ((game.tick & 4u) ? 1 : 0)
                                                                                 : (k * 2 >= game.boss_hp ? 2 : 0), 1);
            if (game.boss_t < 70) {
                text_center(52, "SEVEN HEADS, SEVEN CROWNS", C_CREAM, 1, 0);
                text_center(66, "THE MOUSE KING", C_TITLE_RED, 2, 1);
            } else if (game.phase && game.phase_t < 70) {
                text_center(56, game.phase == 1 ? "THE CASTLE SHAKES!" : "MARY THROWS", C_TITLE_RED, 2, 1);
                if (game.phase == 2) text_center(74, "HER SLIPPER!", C_TITLE_RED, 2, 1);
            }
        } else {
            for (int k = 0; k < game.boss_max; ++k)
                spr_add(SPR_FX + (k < game.boss_hp ? 3 : 4), 184 + k * 9, 17, 0, 0, 1);
        }
    }
    if (game.phase == 3 && !game.cleared) text_center(60, "THE CROWNS FALL!", C_TITLE, 2, 1);
}

/* ---- the bands above and below the game -------------------------------------------- */

static void bands_update(void) {
    char top[48], bottom[48], n[12];
    top[0] = bottom[0] = 0;
    cat(top, "THE NUTHACKER  ");
    cat(top, v.player);
    if (v.net_joined) {
        cat(top, "  PARTY ");
        num_to(n, (uint32_t)v.peer_count + 1u, 1, '0');
        cat(top, n);
    }
    if (v.app == APP_PLAY || v.app == APP_PAUSE) {
        cat(bottom, "STAGE ");
        num_to(n, (uint32_t)game.stage + 1u, 1, '0');
        cat(bottom, n);
        cat(bottom, "  TIME ");
        num_to(n, game.stage_ticks / 30u, 3, '0');
        cat(bottom, n);
        cat(bottom, "  BEST ");
        num_to(n, v.prefs.best, 1, '0');
        cat(bottom, n);
    } else {
        cat(bottom, "A JUMP  B STRIKE  START PAUSE");
    }
    if (!str_eq(top, v.band_top)) {
        str_copy(v.band_top, top, sizeof v.band_top);
        prg32_band_set_text(PRG32_BAND_TOP, v.band_top);
    }
    if (!str_eq(bottom, v.band_bottom)) {
        str_copy(v.band_bottom, bottom, sizeof v.band_bottom);
        prg32_band_set_text(PRG32_BAND_BOTTOM, v.band_bottom);
    }
}

/* ---- the screens ------------------------------------------------------------------- */

static void menu_line(int i, char *buf) {
    char n[8];
    buf[0] = 0;
    switch (i) {
    case MENU_START: cat(buf, "START THE ADVENTURE"); break;
    case MENU_HERO: cat(buf, v.prefs.hero ? "HERO: MURR THE CAT" : "HERO: THE NUTCRACKER"); break;
    case MENU_STAGE:
        cat(buf, "STAGE: ");
        num_to(n, (uint32_t)v.menu_stage_value + 1u, 1, '0');
        cat(buf, n);
        break;
    case MENU_PARTY: cat(buf, v.prefs.party ? "NETWORK PARTY: ON" : "NETWORK PARTY: OFF"); break;
    case MENU_SOUND: cat(buf, v.prefs.sound ? "SOUND: EFFECTS ONLY" : "SOUND: MUSIC + EFFECTS"); break;
    case MENU_BOARD: cat(buf, "HALL OF NUTS"); break;
    case MENU_NAME: cat(buf, "PLAYER: "); cat(buf, v.player); break;
    case MENU_CREDITS: cat(buf, "CREDITS"); break;
    default: break;
    }
}

/* the extended title */
static void title_lines(int y) {
    text_center(y, "A NUTCRACKER ADVENTURE", C_GOLD, 1, 0);
    text_center(y + 10, "A RISC-V CHRISTMAS TALE", C_CREAM, 1, 0);
    text_center(y + 20, "AN ORIGINAL PRG32 VIDEO GAME", C_CREAM, 1, 0);
}

static void draw_title(void) {
    char buf[40];
    v.spr_count = 0;
    v.text_count = 0;
    int t = v.app_tick;
    /* the parlour, slowly panning, with the heroes in front */
    int cam = (int)(v.title_scroll >> 2);
    text_center(6, "THE NUTHACKER", C_TITLE, 3, 1);
    title_lines(34);
    spr_add(SPR_NUT + ((t / 10) % 4 == 0 ? 0 : ((t / 10) % 4)), 8, 92, 0, v.prefs.hero == HERO_NUT ? 0 : 2, 2);
    spr_add(SPR_MURR + ((t / 8) % 4), 264, 150, 1, v.prefs.hero == HERO_MURR ? 0 : 2, 2);
    spr_add(SPR_MARY, 276, 100, 1, 0, 1);
    spr_add(SPR_DROSS, 292, 92 + ((t / 30) & 1), 1, 0, 1);
    /* the Mouse King peeking in from the corner */
    spr_add(SPR_KING + ((t / 12) & 1), 0, 136 + ((t / 24) & 1), 0, 0, 1);
    panel.x0 = 62;
    panel.x1 = 258;
    panel.y0 = 68;
    panel.y1 = 68 + MENU_COUNT * 12 + 8;
    for (int i = 0; i < MENU_COUNT; ++i) {
        menu_line(i, buf);
        int sel = i == v.menu;
        text_center(74 + i * 12, buf, sel ? C_GOLD : C_LGREY, 1, 0);
        if (sel && (t & 8)) {
            spr_add(SPR_ITEM + 0, panel.x0 + 4, 72 + i * 12, 0, 0, 1);
        }
    }
    if (v.prefs.best) {
        char n[12];
        buf[0] = 0;
        cat(buf, "BEST ");
        num_to(n, v.prefs.best, 1, '0');
        cat(buf, n);
        text_center(177, buf, C_GOLD, 1, 0);
    }
    text_center(188, "(C) 2026 PRG32 - UNIPARTHENOPE", C_GREY, 1, 0);
    render(cam, 0);
}

static void draw_card(void) {
    v.spr_count = 0;
    v.text_count = 0;
    int st = v.card_stage;
    panel.x0 = 8;
    panel.x1 = 312;
    panel.y0 = 20;
    panel.y1 = 120;
    text_center(32, card_text[st][0], C_TITLE, 1, 1);
    for (int i = 1; i < 4; ++i)
        text_center(52 + i * 14, card_text[st][i], i == 3 ? C_GOLD : C_WHITE, 1, 0);
    /* the hero walks in from the left; who waits in this chapter stands on the right */
    int hero_h = game.hero.hero ? 16 : 24;
    spr_add((game.hero.hero ? SPR_MURR : SPR_NUT) + 1 + (v.app_tick / 8) % 3, 48, 194 - hero_h * 2, 0, 0, 2);
    {
        int g = card_guest[st], gw = spr_w[g], gh = spr_h[g];
        int sc = gw > 30 ? 1 : 2;
        spr_add(g, 248 + (32 - gw * sc) / 2, 194 - gh * sc, 1, 0, sc);
    }
    if (v.app_tick > 30 && (v.app_tick & 16)) text_center(160, "PRESS A", C_LGREY, 1, 0);
    render((int)(v.app_tick * 2), 0);
}

static void draw_play(void) {
    v.spr_count = 0;
    v.text_count = 0;
    /* an earthquake moves the stage a few pixels, less and less */
    int amp = v.app == APP_PLAY ? (game.shake > 24 ? 3 : (game.shake > 8 ? 2 : (game.shake ? 1 : 0))) : 0;
    v.shake_x = (int8_t)(amp ? (int)(hash2((int)game.tick, 31) % (uint32_t)(2 * amp + 1)) - amp : 0);
    v.shake_y = (int8_t)(amp ? (int)(hash2((int)game.tick, 37) % (uint32_t)(2 * amp + 1)) - amp : 0);
    add_hud();
    add_play_sprites();
    if (v.app == APP_PAUSE) {
        panel.x0 = 96;
        panel.x1 = 224;
        panel.y0 = 70;
        panel.y1 = 124;
        text_center(78, "PAUSED", C_GOLD, 2, 0);
        text_center(98, v.paused_sel ? "  CONTINUE" : "> CONTINUE", v.paused_sel ? C_LGREY : C_WHITE, 1, 0);
        text_center(110, v.paused_sel ? "> QUIT TO TITLE" : "  QUIT TO TITLE", v.paused_sel ? C_WHITE : C_LGREY, 1, 0);
    } else {
        panel.y0 = panel.y1 = 0;
    }
    if (game.cleared && v.app == APP_PLAY) text_center(80, game.stage == NUM_STAGES - 1 ? "VICTORY!" : "STAGE CLEAR!",
                                                       C_TITLE, 2, 1);
    if (game.hero.dead && game.lives <= 1 && !v.demo) text_center(90, "OH NO!", C_RED, 2, 0);
    render((int)game.cam_x + v.shake_x, 1);
}

static void draw_clear(void) {
    char buf[40], n[12];
    v.shake_x = v.shake_y = 0;
    v.spr_count = 0;
    v.text_count = 0;
    add_play_sprites();
    panel.x0 = 56;
    panel.x1 = 264;
    panel.y0 = 40;
    panel.y1 = 152;
    text_center(48, "STAGE CLEAR", C_TITLE, 2, 1);
    buf[0] = 0;
    cat(buf, "WALNUTS     ");
    num_to(n, game.nuts_stage, 4, ' ');
    cat(buf, n);
    text_center(76, buf, C_WHITE, 1, 0);
    buf[0] = 0;
    cat(buf, "MICE        ");
    num_to(n, game.kills, 4, ' ');
    cat(buf, n);
    text_center(90, buf, C_WHITE, 1, 0);
    buf[0] = 0;
    cat(buf, "TIME BONUS ");
    num_to(n, v.clear_shown, 5, ' ');
    cat(buf, n);
    text_center(104, buf, C_GOLD, 1, 0);
    buf[0] = 0;
    cat(buf, "SCORE   ");
    num_to(n, game.score, 8, ' ');
    cat(buf, n);
    text_center(124, buf, C_WHITE, 1, 0);
    if (v.app_tick > 60 && (v.app_tick & 16)) text_center(140, "PRESS A", C_LGREY, 1, 0);
    render((int)game.cam_x, 1);
}

static void draw_gameover(void) {
    char buf[40], n[12];
    v.spr_count = 0;
    v.text_count = 0;
    panel.x0 = 40;
    panel.x1 = 280;
    panel.y0 = 50;
    panel.y1 = 150;
    text_center(60, "GAME OVER", C_TITLE_RED, 3, 1);
    buf[0] = 0;
    cat(buf, "SCORE ");
    num_to(n, game.score, 1, '0');
    cat(buf, n);
    text_center(96, buf, C_WHITE, 1, 0);
    if (v.board_rank) {
        buf[0] = 0;
        cat(buf, "HALL OF NUTS: RANK ");
        num_to(n, v.board_rank, 1, '0');
        cat(buf, n);
        text_center(110, buf, C_GOLD, 1, 0);
    }
    text_center(124, v.store_status == 1 ? "SENT TO THE CARTRIDGE STORE" : "SAVED ON THIS CONSOLE", C_LGREY, 1, 0);
    spr_add(SPR_KING + ((v.app_tick / 40) & 1 ? 3 : (v.app_tick / 10) & 1), 128, 148, 0, 0, 1);
    render((int)(v.app_tick), 0);
}

static void draw_ending(void) {
    v.spr_count = 0;
    v.text_count = 0;
    int t = v.app_tick;
    panel.x0 = 8;
    panel.x1 = 312;
    panel.y0 = 6;
    panel.y1 = 80;
    text_center(14, "THE MOUSE KING IS DEFEATED!", C_TITLE, 1, 1);
    text_center(32, "THE SPELL IS BROKEN: THE NUTCRACKER", C_WHITE, 1, 0);
    text_center(44, "IS YOUNG DROSSELMEIER AGAIN. HE LAYS", C_WHITE, 1, 0);
    text_center(56, "THE SEVEN CROWNS AT MARY'S FEET, AND", C_WHITE, 1, 0);
    text_center(68, "SHE IS QUEEN OF THE MARZIPAN CASTLE.", C_WHITE, 1, 0);
    spr_add(t < 60 && (t & 4) ? SPR_NUT : SPR_YOUNG, 100, t < 60 && (t & 4) ? 100 : 96, 0, 0, 2);
    spr_add(SPR_MARY, 150, 100, 1, 0, 2);
    spr_add(SPR_DROSS, 40, 104, 0, 0, 2);
    spr_add(SPR_MURR + ((t / 8) % 4), 196, 120, 1, 0, 2);
    spr_add(SPR_MIES, 250, 120, 1, 0, 2);
    for (int k = 0; k < 7; ++k) spr_add(SPR_CROWN, 100 + k * 18, 160 + ((t / 6 + k) % 4 == 0 ? -2 : 0), 0, 0, 1);
    if (t > 90 && (t & 16)) text_center(184, "THE END - PRESS A", C_GOLD, 1, 0);
    render(t, 0);
}

static const char credits[13][40] = {
    "CONCEPT AND LEAD: RAFFAELE MONTELLA", "GAME, ART, ARRANGEMENT: CLAUDE CODE", "MUSIC FROM THE NUTCRACKER, OP. 71",
    "THE NUTHACKER IS AN INDEPENDENT,", "OPEN-SOURCE VIDEO GAME INSPIRED BY THE", "PUBLIC-DOMAIN LITERARY WORKS OF",
    "E. T. A. HOFFMANN AND THE MUSICAL", "COMPOSITIONS OF PYOTR ILYICH", "TCHAIKOVSKY.",
    "IT IS NOT AFFILIATED WITH, ENDORSED", "BY, OR ASSOCIATED WITH ANY", "CONTEMPORARY COMMERCIAL ADAPTATION OF",
    "THE NUTCRACKER.",
};

static void draw_credits(void) {
    v.spr_count = 0;
    v.text_count = 0;
    panel.x0 = 4;
    panel.x1 = 316;
    panel.y0 = 4;
    panel.y1 = 196;
    text_center(10, "THE NUTHACKER", C_TITLE, 2, 1);
    title_lines(30);
    for (int i = 0; i < 13; ++i)
        text_center(65 + i * 9 + (i > 2 ? 6 : 0) + (i > 8 ? 5 : 0), credits[i], i > 2 ? C_WHITE : C_GOLD, 1, 0);
    render((int)(v.app_tick / 2), 0);
}

static void draw_board(void) {
    char buf[40], n[12];
    v.spr_count = 0;
    v.text_count = 0;
    panel.x0 = 16;
    panel.x1 = 304;
    panel.y0 = 10;
    panel.y1 = 190;
    if (v.board_page == 0) {
        text_center(18, "HALL OF NUTS", C_TITLE, 2, 1);
        text_center(38, "THIS CONSOLE", C_LGREY, 1, 0);
        for (int i = 0; i < BOARD_N; ++i) {
            buf[0] = 0;
            num_to(n, (uint32_t)i + 1u, 2, ' ');
            cat(buf, n);
            cat(buf, ". ");
            if (i < (int)v.board.count) {
                const board_entry_t *e = &v.board.e[i];
                char nm[12];
                str_copy(nm, e->name, sizeof nm);
                upper_name(nm);
                int l = str_len(nm);
                cat(buf, nm);
                for (; l < 10; ++l) cat(buf, " ");
                num_to(n, e->score, 8, ' ');
                cat(buf, n);
                cat(buf, e->hero ? " MURR" : "  NUT");
                cat(buf, " S");
                num_to(n, (uint32_t)e->stage + 1u, 1, '0');
                cat(buf, n);
                if (e->party) cat(buf, "*");
            } else {
                cat(buf, "-----------       0");
            }
            text_add(28, 54 + i * 11, buf, i + 1 == v.board_rank ? C_GOLD : C_WHITE, 1, 0);
            if (i < 3 && i < (int)v.board.count) spr_add(SPR_CROWN, 288, 54 + i * 11, 0, 0, 1);
        }
        text_center(166, "* SCORED IN A NETWORK PARTY", C_GREY, 1, 0);
    } else {
        text_center(18, "THE PARTY", C_TITLE, 2, 1);
        text_center(38, v.net_joined ? "LIVE SCORES OF THE FRIENDS ONLINE" : "NETWORK PARTY IS OFF", C_LGREY, 1, 0);
        buf[0] = 0;
        cat(buf, "YOU      ");
        num_to(n, game.score, 8, ' ');
        cat(buf, n);
        text_add(48, 60, buf, C_GOLD, 1, 0);
        for (int i = 0; i < v.peer_count; ++i) {
            buf[0] = 0;
            cat(buf, "PLAYER ");
            num_to(n, v.peer[i].id % 100u, 2, '0');
            cat(buf, n);
            num_to(n, v.peer[i].score, 8, ' ');
            cat(buf, n);
            cat(buf, v.peer[i].hero ? " MURR S" : "  NUT S");
            num_to(n, (uint32_t)v.peer[i].stage + 1u, 1, '0');
            cat(buf, n);
            text_add(48, 74 + i * 12, buf, C_WHITE, 1, 0);
        }
        text_center(160, "A: THE CARTRIDGE STORE BOARD", C_LGREY, 1, 0);
    }
    text_center(178, "LEFT/RIGHT PAGE   B BACK", C_GREY, 1, 0);
    render((int)(v.app_tick / 2), 0);
}

/* ---- update ------------------------------------------------------------------------ */

static uint32_t read_input(void) {
    uint32_t p = prg32_input_read(), in = 0;
    if (p & PRG32_BTN_LEFT) in |= IN_LEFT;
    if (p & PRG32_BTN_RIGHT) in |= IN_RIGHT;
    if (p & PRG32_BTN_UP) in |= IN_UP;
    if (p & PRG32_BTN_DOWN) in |= IN_DOWN;
    if (p & PRG32_BTN_A) in |= IN_JUMP;
    if (p & (PRG32_BTN_B | PRG32_BTN_C)) in |= IN_ATTACK;
    if (p & PRG32_BTN_START) in |= 64u;
    return in;
}

#define IN_START 64u

static void menu_change(int dir) {
    switch (v.menu) {
    case MENU_HERO: v.prefs.hero ^= 1; prefs_save(); break;
    case MENU_STAGE: {
        int s = (int)v.menu_stage_value + dir;
        if (s < 0) s = v.prefs.max_stage;
        if (s > v.prefs.max_stage) s = 0;
        v.menu_stage_value = (uint8_t)s;
        break;
    }
    case MENU_PARTY:
        v.prefs.party ^= 1;
        prefs_save();
        if (v.prefs.party) net_join();
        else net_leave();
        break;
    case MENU_SOUND:
        v.prefs.sound ^= 1;
        prefs_save();
        music_for(SONG_TITLE);
        break;
    default: break;
    }
    nh_sfx(&v.music, SFX_MENU, 0);
}

/* the attract demo: Nuremberg, the Lake of Almond Milk, the Mouse King, then the rest */
static const uint8_t demo_order[NUM_STAGES] = {4, 8, 12, 5, 6, 9, 3, 11, 2, 7, 10, 1, 0};

static void tick_title(uint32_t in, uint32_t pr) {
    v.title_scroll += 3;
    if (pr) v.idle = 0;
    else if (++v.idle > IDLE_TO_DEMO) {
        v.demo_stage = 0;
        new_game(1, demo_order[0]);
        return;
    }
    if (pr & IN_UP) { v.menu = (uint8_t)((v.menu + MENU_COUNT - 1) % MENU_COUNT); nh_sfx(&v.music, SFX_MENU, 0); }
    if (pr & IN_DOWN) { v.menu = (uint8_t)((v.menu + 1) % MENU_COUNT); nh_sfx(&v.music, SFX_MENU, 0); }
    if (pr & IN_LEFT) menu_change(-1);
    if (pr & IN_RIGHT) menu_change(1);
    if (pr & (IN_JUMP | IN_START)) {
        nh_sfx(&v.music, SFX_OK, 0);
        switch (v.menu) {
        case MENU_START: case MENU_STAGE: new_game(0, v.menu_stage_value); break;
        case MENU_BOARD: v.board_page = 0; v.board_rank = 0; go(APP_BOARD); music_for(SONG_BOARD); break;
        case MENU_CREDITS: v.credits_end = 0; go(APP_CREDITS); music_for(SONG_ENDING); break;
        case MENU_NAME:
            prg32_score_player_prompt();
            player_name();
            for (int i = 0; i < VIEW_H; ++i) v.row_hash[i] = 0;
            palette_fixed();
            palette_stage(0);
            break;
        default: menu_change(1); break;
        }
    }
    (void)in;
}

static void finish_game(int app) {
    if (!game.demo && !v.name_asked && (str_eq(v.player, "MARY") || str_eq(v.player, "PLAYER"))) {
        /* the first score of this console: ask for a name once */
        v.name_asked = 1;
        prg32_score_player_prompt();
        player_name();
        palette_fixed();
        palette_stage(game.stage);
    }
    submit_score();
    go(app);
}

static void tick_play(uint32_t in, uint32_t pr) {
    if (v.demo) {
        if (pr & (IN_JUMP | IN_START | IN_ATTACK)) {
            to_title();
            return;
        }
        static uint32_t auto_prev;
        uint32_t a = nh_autopilot(&game, auto_prev);
        uint32_t apr = a & ~auto_prev;
        auto_prev = a;
        in = a;
        pr = apr;
        int limit = game.stage == NUM_STAGES - 1 ? 90 * 30 : 15 * 15;
        if (v.app_tick > limit || (game.cleared && game.clear_timer > 90)) {
            if (++v.demo_stage >= NUM_STAGES) {
                to_title();
                return;
            }
            new_game(1, demo_order[v.demo_stage]);
            return;
        }
    } else if (pr & IN_START) {
        v.paused_sel = 0;
        go(APP_PAUSE);
        return;
    }
    nh_tick(&game, in, pr);
    play_events(game.events);
    if (game.over) {
        music_for(SONG_GAMEOVER);
        finish_game(APP_GAMEOVER);
        return;
    }
    if (game.cleared && game.clear_timer == 1) {
        music_for(SONG_CLEAR);
        if (!v.demo && game.stage + 1 > v.prefs.max_stage && game.stage + 1 < NUM_STAGES) {
            v.prefs.max_stage = (uint8_t)(game.stage + 1);
            prefs_save();
        }
    }
    if (game.cleared && game.clear_timer > 75 && !v.demo) {
        int secs = game.stage_ticks / 30;
        v.clear_bonus = secs < 240 ? (uint32_t)(240 - secs) * 20u : 0u;
        v.clear_shown = 0;
        go(APP_CLEAR);
    }
}

static void tick_clear(uint32_t pr) {
    if (v.clear_shown < v.clear_bonus) {
        uint32_t step = v.clear_bonus / 40u + 10u;
        if (v.clear_shown + step > v.clear_bonus) step = v.clear_bonus - v.clear_shown;
        v.clear_shown += step;
        game.score += step;
        if ((v.app_tick & 1) == 0) nh_sfx(&v.music, SFX_MENU, 0);
    }
    if (v.app_tick > 60 && (pr & (IN_JUMP | IN_START))) {
        if (game.stage + 1 >= NUM_STAGES) {
            go(APP_ENDING);
            music_for(SONG_ENDING);
            game.kills = 0;
        } else {
            game.kills = 0;
            begin_stage(game.stage + 1);
        }
    }
}

static void tick(uint32_t in, uint32_t pr) {
    ++v.app_tick;
    switch (v.app) {
    case APP_TITLE: tick_title(in, pr); break;
    case APP_CARD:
        if ((v.app_tick > 30 && (pr & (IN_JUMP | IN_START))) || v.app_tick > 150) start_play_stage();
        break;
    case APP_PLAY: tick_play(in, pr); break;
    case APP_PAUSE:
        if (pr & (IN_UP | IN_DOWN)) { v.paused_sel ^= 1; nh_sfx(&v.music, SFX_MENU, 0); }
        if (pr & (IN_START | IN_JUMP)) {
            if (v.paused_sel) { submit_score(); to_title(); }
            else go(APP_PLAY);
        }
        break;
    case APP_CLEAR: tick_clear(pr); break;
    case APP_GAMEOVER:
        if (v.app_tick > 60 && (pr & (IN_JUMP | IN_START))) { v.board_page = 0; go(APP_BOARD); music_for(SONG_BOARD); }
        break;
    case APP_ENDING:
        if (v.app_tick == 2) finish_game(APP_ENDING), v.app_tick = 3;
        if (v.app_tick > 90 && (pr & (IN_JUMP | IN_START))) { v.credits_end = 1; go(APP_CREDITS); }
        break;
    case APP_CREDITS:   /* after the ending the Hall of Nuts follows */
        if (v.app_tick > 15 && (pr & (IN_JUMP | IN_START | IN_ATTACK))) {
            if (v.credits_end) { v.board_page = 0; go(APP_BOARD); music_for(SONG_BOARD); }
            else to_title();
        }
        break;
    case APP_BOARD:
        if (pr & (IN_LEFT | IN_RIGHT)) { v.board_page ^= 1; for (int i = 0; i < VIEW_H; ++i) v.row_hash[i] = 0; }
        if (v.board_page == 1 && (pr & IN_JUMP)) {
            prg32_score_sync_remote();
            prg32_scoreboard_show(SCORE_GAME, "THE NUTHACKER - STORE");
            palette_fixed();
            palette_stage(v.pal_stage);
            for (int i = 0; i < VIEW_H; ++i) v.row_hash[i] = 0;
        }
        if (pr & (IN_ATTACK | IN_START) || (v.board_page == 0 && (pr & IN_JUMP))) to_title();
        break;
    default: break;
    }
    if (v.app != APP_PAUSE) snow_tick();
    net_tick();   /* the party keeps going on every screen */
    palette_cycle(game.tick + v.app_tick);
    battle_light();
    /* the Mouse King's music runs faster from phase to phase */
    v.music.tempo = (uint8_t)(v.music.song == SONG_KING ? (game.phase > 2 ? 2 : game.phase) : 0);
    if (v.app != APP_PLAY) ++game.tick;
    nh_music_tick(&v.music);
}

/* ---- the cartridge's three entry points ---------------------------------------------- */

void nuthacker_init(void) {
    memset(&v, 0, sizeof v);
    memset(&game, 0, sizeof game);
    v.music.volume = 8;
    palette_fixed();
    prefs_load();
    player_name();
    v.menu_stage_value = 0;
    prg32_band_set_mode(PRG32_BAND_TOP, PRG32_BAND_MODE_CUSTOM);
    prg32_band_set_mode(PRG32_BAND_BOTTOM, PRG32_BAND_MODE_CUSTOM);
    prg32_band_set_colors(PRG32_BAND_TOP, 0xffe0, 0x7800);
    prg32_band_set_colors(PRG32_BAND_BOTTOM, 0xffff, 0x0200);
    for (int i = 0; i < SNOW_N; ++i) {
        v.snow_x[i] = (int16_t)(hash2(i, 1) % (VIEW_W * 16u));
        v.snow_y[i] = (int16_t)(hash2(i, 2) % (VIEW_H * 16u));
        v.snow_s[i] = (uint8_t)(hash2(i, 3) % 4u);
    }
    if (v.prefs.party) net_join();
    to_title();
    v.last_ms = prg32_ticks_ms();
}

void nuthacker_update(void) {
    uint32_t now = prg32_ticks_ms();
    uint32_t in = read_input();
    v.pressed_acc |= in & ~v.prev_in;
    v.accum += now - v.last_ms;
    v.last_ms = now;
    if (v.accum > TICK_MS * MAX_CATCH_UP) v.accum = TICK_MS * MAX_CATCH_UP;
    while (v.accum >= TICK_MS) {
        v.accum -= TICK_MS;
        uint32_t pr = v.pressed_acc;
        v.pressed_acc = 0;
        tick(in, pr);
    }
    v.prev_in = in;
    if ((v.app_tick & 15) == 0) bands_update();
}

void nuthacker_draw(void) {
    switch (v.app) {
    case APP_TITLE: draw_title(); break;
    case APP_CARD: draw_card(); break;
    case APP_PLAY: case APP_PAUSE: draw_play(); break;
    case APP_CLEAR: draw_clear(); break;
    case APP_GAMEOVER: draw_gameover(); break;
    case APP_ENDING: draw_ending(); break;
    case APP_BOARD: draw_board(); break;
    case APP_CREDITS: draw_credits(); break;
    default: break;
    }
}
