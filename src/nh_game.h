/*
 * nh_game.h - the rules of The Nuthacker: the stage map, the heroes, the mice,
 * collisions and scoring. No PRG32 call is made here, so tests/test_core.c runs
 * it on the workstation; what should be heard or seen is reported in
 * game.events and drawn by nuthacker.c.
 *
 * Units: positions are 1/16 pixel (FP = 4 bits), one tick is 1/30 s.
 */
#ifndef NH_GAME_H
#define NH_GAME_H

#include <stdint.h>

#define FP 4
#define TILE 16
#define MAX_W 255
#define MAX_ENT 40
#define MAX_SPAWN 128
#define VIEW_W 320
#define VIEW_H 200
#define CAM_Y 8            /* the stage is 208 px high: row 0 is half hidden */

/* tile flags, from tile_info (tools/build_art.py) */
#define TF_SOLID 1
#define TF_ONEWAY 2
#define TF_HAZARD 4
#define TF_WATER 8
#define TF_BREAK 16
#define T_NUTBOX 9

enum {
    ET_NONE, ET_MOUSE, ET_GRENADIER, ET_HOPPER, ET_FLY, ET_KING, ET_WALNUT, ET_GOLDNUT, ET_PLUM,
    ET_CANDLE, ET_RAFT, ET_SWAN, ET_LIFT, ET_EXIT,
    /* made during play */
    ET_CHEESE, ET_CROWN, ET_PUFF, ET_SPARK, ET_POPNUT,
    /* placed in a stage, added in 1.1 */
    ET_CAVALRY, ET_QUEEN,
    /* made in the last battle, added in 1.2 */
    ET_WAVE, ET_DEBRIS, ET_SLIPPER
};

/* The Mouse King: each of his seven crowns takes two blows, and the battle
 * has three phases. A hero who falls comes back to the phase he had reached. */
#define KING_HP 14
#define KING_HP2 10     /* the castle shakes: marzipan falls, he charges, the cavalry comes */
#define KING_HP3 4      /* Mary throws her slipper; he fights on in a rage */
enum { KS_PROWL, KS_STRUCK = 2, KS_ROAR = 4, KS_DYING, KS_AIM, KS_CHARGE, KS_DAZED, KS_LEAP };

/* the mice that fight (the bosses are the Mouse King and Dame Mouserinks) */
static int nh_is_boss(int t) { return t == ET_KING || t == ET_QUEEN; }
static int nh_is_enemy(int t) {
    return (t >= ET_MOUSE && t <= ET_KING) || t == ET_CAVALRY || t == ET_QUEEN;
}

enum { HERO_NUT, HERO_MURR };

#define IN_LEFT 1u
#define IN_RIGHT 2u
#define IN_UP 4u
#define IN_DOWN 8u
#define IN_JUMP 16u
#define IN_ATTACK 32u

/* events of one tick, for sound and effects */
#define EV_JUMP (1u << 0)
#define EV_SLASH (1u << 1)
#define EV_NUT (1u << 2)
#define EV_GOLD (1u << 3)
#define EV_PLUM (1u << 4)
#define EV_STOMP (1u << 5)
#define EV_KILL (1u << 6)
#define EV_HURT (1u << 7)
#define EV_DIE (1u << 8)
#define EV_BOX (1u << 9)
#define EV_CHECK (1u << 10)
#define EV_CLEAR (1u << 11)
#define EV_BOSSHIT (1u << 12)
#define EV_THROW (1u << 13)
#define EV_SPLASH (1u << 14)
#define EV_1UP (1u << 15)
#define EV_BOSS (1u << 16)
#define EV_LAND (1u << 17)
#define EV_GAMEOVER (1u << 18)
#define EV_DOUBLE (1u << 19)
#define EV_BOSSDOWN (1u << 20)
#define EV_CHARGE (1u << 21)
#define EV_ROAR (1u << 22)
#define EV_QUAKE (1u << 23)
#define EV_CROWN (1u << 24)

typedef struct {
    uint8_t type, state, dir, hp;
    int32_t x, y;           /* top-left of the hitbox, 1/16 px */
    int16_t vx, vy;
    int16_t timer, anim;
    int32_t x0, y0;         /* movers: origin */
    int16_t range;          /* movers: travel in px */
    uint8_t spawn;          /* index in the stage's spawn list, 255 for none */
    uint8_t w, h;           /* hitbox in px */
} ent_t;

typedef struct {
    int32_t x, y;
    int16_t vx, vy;
    uint8_t hero, dir, on_ground, air_jumps;
    int16_t attack, hurt, invinc, coyote, jump_buf;
    uint8_t hearts, jump_held, dead, landed;
    int8_t riding;
    int16_t dead_t;
    uint16_t walk;
    uint8_t w, h;
} hero_t;

typedef struct {
    uint8_t stage, width;
    uint8_t map[13][MAX_W];
    const uint8_t *spawns;          /* 3 bytes per entry */
    uint8_t spawn_count;
    uint8_t done[MAX_SPAWN / 8];    /* collected or defeated: never again */
    uint8_t live[MAX_SPAWN / 8];    /* on stage now */
    ent_t e[MAX_ENT];
    hero_t hero;
    int32_t cam_x;                  /* px */
    int32_t check_x, check_y;       /* 1/16 px */
    uint32_t score, tick, events;
    uint16_t nuts, nuts_stage, kills, stage_ticks;
    uint8_t lives, cleared, over, demo, carol, boss_lock, boss_hp, boss_max;
    uint8_t clear_timer;
    int32_t arena_x;                /* px; camera locks here for the boss */
    uint8_t phase;                  /* the last battle: 0..2, 3 when the King falls */
    uint8_t boss_keep;              /* the King's strength when his phase began */
    uint8_t shake, flash;           /* ticks left of an earthquake, of a lightning flash */
    uint16_t boss_t, phase_t;       /* ticks since the battle, the phase began */
    int32_t safe_x, safe_y;         /* demo: last ground stood on */
} game_t;

/* ---- the map -------------------------------------------------------------- */

static uint8_t nh_tile(const game_t *g, int tx, int ty) {
    if (tx < 0 || tx >= g->width) return 2;     /* the stage's ends are walls */
    if (ty < 0) return 0;
    if (ty >= 13) return 0;
    return g->map[ty][tx];
}

static uint8_t nh_flags(const game_t *g, int tx, int ty) {
    uint8_t t = nh_tile(g, tx, ty);
    if (!t) return 0;
    return tile_info[stage_theme[g->stage] * 16 + t] & 31u;
}

/* flags at a pixel */
static uint8_t nh_pflags(const game_t *g, int px, int py) {
    return nh_flags(g, px >> 4, py >> 4);
}

static int nh_solid_px(const game_t *g, int px, int py) {
    return (nh_pflags(g, px, py) & TF_SOLID) != 0;
}

static void nh_load_map(game_t *g, int stage) {
    const uint8_t *p = level_map + level_map_off[stage];
    int x = 0;
    g->width = level_width[stage];
    while (*p && x < MAX_W) {
        int n = *p++;
        for (int k = 0; k < n && x < MAX_W; ++k, ++x) {
            for (int y = 0; y < 13; ++y) {
                uint8_t b = p[y >> 1];
                g->map[y][x] = (y & 1) ? (b & 15u) : (b >> 4);
            }
        }
        p += 7;
    }
    g->spawns = level_ents + level_ent_off[stage];
    int c = 0;
    while (g->spawns[c * 3] && c < MAX_SPAWN) ++c;
    g->spawn_count = (uint8_t)c;
}

/* ---- entities ------------------------------------------------------------- */

static int nh_bit(const uint8_t *set, int i) { return (set[i >> 3] >> (i & 7)) & 1; }
static void nh_setbit(uint8_t *set, int i, int on) {
    if (on) set[i >> 3] |= (uint8_t)(1u << (i & 7));
    else set[i >> 3] &= (uint8_t)~(1u << (i & 7));
}

static ent_t *nh_new(game_t *g, int type) {
    for (int i = 0; i < MAX_ENT; ++i) {
        if (g->e[i].type == ET_NONE) {
            ent_t *e = &g->e[i];
            uint8_t *b = (uint8_t *)e;
            for (unsigned k = 0; k < sizeof *e; ++k) b[k] = 0;
            e->type = (uint8_t)type;
            e->spawn = 255;
            return e;
        }
    }
    return 0;
}

static void nh_effect(game_t *g, int type, int px, int py, int vx, int vy) {
    ent_t *e = nh_new(g, type);
    if (!e) return;
    e->x = px * (1 << FP);
    e->y = py * (1 << FP);
    e->vx = (int16_t)vx;
    e->vy = (int16_t)vy;
    e->timer = type == ET_CROWN ? 60 : (type == ET_POPNUT ? 26 : 12);
    e->w = 8;
    e->h = 8;
}

static void nh_kill_ent(game_t *g, ent_t *e) {
    if (e->spawn != 255) {
        nh_setbit(g->live, e->spawn, 0);
        nh_setbit(g->done, e->spawn, 1);
    }
    e->type = ET_NONE;
}

static void nh_drop_ent(game_t *g, ent_t *e) {   /* off screen: may come back */
    if (e->spawn != 255) nh_setbit(g->live, e->spawn, 0);
    e->type = ET_NONE;
}

static void nh_spawn_one(game_t *g, int i) {
    const uint8_t *s = g->spawns + i * 3;
    int type = s[0];
    ent_t *e = nh_new(g, type);
    if (!e) return;
    e->spawn = (uint8_t)i;
    nh_setbit(g->live, i, 1);
    int tx = s[1], ty = s[2] & 15, param = s[2] >> 4;
    int px = tx * TILE, py = ty * TILE;
    e->dir = 0;
    switch (type) {
    case ET_MOUSE: case ET_GRENADIER: case ET_HOPPER:
        e->w = 12; e->h = 13;
        px += 2; py += 3;
        e->hp = type == ET_GRENADIER ? 2 : 1;
        e->timer = (int16_t)(20 + (i * 17) % 50);
        break;
    case ET_FLY:
        e->w = 12; e->h = 9;
        e->hp = 1;
        break;
    case ET_KING:
        e->w = 40; e->h = 44;
        py -= 28;
        g->boss_hp = g->boss_keep ? g->boss_keep : KING_HP;
        g->boss_max = KING_HP;
        g->phase = g->boss_hp > KING_HP2 ? 0 : (g->boss_hp > KING_HP3 ? 1 : 2);
        g->arena_x = (g->width * TILE) - VIEW_W;
        break;
    case ET_QUEEN:
        e->w = 24; e->h = 30;
        px += 4;
        py -= 14;
        e->hp = 5;
        g->boss_hp = 5;
        g->boss_max = 5;
        g->arena_x = (g->width * TILE) - VIEW_W;
        break;
    case ET_CAVALRY:
        e->w = 20; e->h = 14;
        py += 2;
        e->hp = 1;
        e->timer = 30;
        break;
    case ET_WALNUT: case ET_GOLDNUT: case ET_PLUM:
        e->w = 12; e->h = 12;
        px += 2; py += 2;
        break;
    case ET_CANDLE:
        e->w = 10; e->h = 16;
        px += 3;
        e->state = (g->check_x >> FP) >= px ? 1 : 0;
        break;
    case ET_RAFT: case ET_SWAN:
        e->w = 32; e->h = type == ET_SWAN ? 6 : 6;
        e->range = (int16_t)(param * TILE);
        py += 10;
        break;
    case ET_LIFT:
        e->w = 32; e->h = 6;
        e->range = (int16_t)(param * TILE);
        break;
    case ET_EXIT:
        e->w = 14; e->h = 24;
        py -= 8;
        break;
    default:
        break;
    }
    e->x = px * (1 << FP);
    e->y = py * (1 << FP);
    e->x0 = e->x;
    e->y0 = e->y;
}

static void nh_spawn_scan(game_t *g) {
    int left = (g->cam_x >> 4) - 2, right = ((g->cam_x + VIEW_W) >> 4) + 2;
    for (int i = 0; i < g->spawn_count; ++i) {
        int tx = g->spawns[i * 3 + 1];
        if (tx < left || tx > right) continue;
        if (nh_bit(g->done, i) || nh_bit(g->live, i)) continue;
        nh_spawn_one(g, i);
    }
}

/* ---- the hero ------------------------------------------------------------- */

static void nh_hero_place(game_t *g, int32_t x, int32_t y) {
    hero_t *h = &g->hero;
    h->x = x;
    h->y = y;
    h->vx = h->vy = 0;
    h->dir = 0;
    h->attack = 0;
    h->hurt = 40;
    h->dead = 0;
    h->riding = -1;
    h->w = h->hero == HERO_NUT ? 10 : 14;
    h->h = h->hero == HERO_NUT ? 21 : 12;
}

static void nh_start_stage(game_t *g, int stage) {
    g->stage = (uint8_t)stage;
    nh_load_map(g, stage);
    for (int i = 0; i < MAX_SPAWN / 8; ++i) g->done[i] = g->live[i] = 0;
    for (int i = 0; i < MAX_ENT; ++i) g->e[i].type = ET_NONE;
    g->hero.hearts = 3;
    g->check_x = (2 * TILE) * (1 << FP);
    g->check_y = (8 * TILE) * (1 << FP);
    /* stand on the ground at column 2 */
    for (int ty = 0; ty < 13; ++ty) {
        if (nh_flags(g, 2, ty) & TF_SOLID) {
            g->check_y = ((ty * TILE) - 22) * (1 << FP);
            break;
        }
    }
    nh_hero_place(g, g->check_x, g->check_y);
    g->hero.hurt = 0;
    g->cam_x = 0;
    g->cleared = 0;
    g->clear_timer = 0;
    g->boss_lock = 0;
    g->boss_hp = 0;
    g->boss_keep = g->phase = g->shake = g->flash = 0;
    g->boss_t = g->phase_t = 0;
    g->arena_x = 0x7fffffff;
    g->stage_ticks = 0;
    g->nuts_stage = 0;
    g->safe_x = g->check_x;
    g->safe_y = g->check_y;
    nh_spawn_scan(g);
}

static void nh_new_game(game_t *g, int hero, int stage) {
    g->score = 0;
    g->nuts = 0;
    g->kills = 0;
    g->lives = 3;
    g->over = 0;
    g->hero.hero = (uint8_t)hero;
    nh_start_stage(g, stage);
}

static void nh_add_score(game_t *g, uint32_t pts) {
    g->score += g->carol ? pts * 2u : pts;
}

static void nh_add_nuts(game_t *g, int n) {
    for (int i = 0; i < n; ++i) {
        ++g->nuts;
        ++g->nuts_stage;
        nh_add_score(g, 10);
        if (g->nuts % 100u == 0) {
            if (g->lives < 9) ++g->lives;
            g->events |= EV_1UP;
        }
    }
}

static void nh_hurt(game_t *g) {
    hero_t *h = &g->hero;
    if (h->hurt > 0 || h->invinc > 0 || h->dead || g->cleared || g->phase == 3) return;
    if (g->demo) { h->hurt = 30; return; }
    if (h->hearts > 0) --h->hearts;
    h->hurt = 50;
    h->vy = -70;
    h->vx = (int16_t)(h->dir ? 30 : -30);
    g->events |= EV_HURT;
    if (h->hearts == 0) {
        h->dead = 1;
        h->dead_t = 50;
        h->vy = -120;
        g->events |= EV_DIE;
    }
}

static void nh_fall_death(game_t *g, int water) {
    hero_t *h = &g->hero;
    if (h->dead) return;
    if (water) g->events |= EV_SPLASH;
    if (g->demo) {   /* the demo never loses: back to the last ground */
        nh_hero_place(g, g->safe_x, g->safe_y - (8 * (1 << FP)));
        return;
    }
    h->hearts = 0;
    h->dead = 1;
    h->dead_t = 40;
    h->vy = 0;
    g->events |= EV_DIE;
}

/* Box move along one axis with tile collision. Returns contact bits:
 * 1 left/right wall, 2 floor, 4 ceiling. Also breaks nut boxes from below. */
static int nh_move_box(game_t *g, int32_t *px, int32_t *py, int w, int h, int dx, int dy, int is_hero) {
    int contact = 0;
    if (dx) {
        int32_t nx = *px + dx;
        int x = (int)(dx > 0 ? ((nx >> FP) + w - 1) : (nx >> FP));
        int y0 = (int)(*py >> FP), y1 = y0 + h - 1;
        int hit = 0;
        for (int y = y0; y <= y1; y += 8) if (nh_solid_px(g, x, y)) hit = 1;
        if (nh_solid_px(g, x, y1)) hit = 1;
        if (hit) {
            if (dx > 0) nx = ((int32_t)((x >> 4) * TILE - w)) * (1 << FP);
            else nx = ((int32_t)(((x >> 4) + 1) * TILE)) * (1 << FP);
            contact |= 1;
        }
        *px = nx;
    }
    if (dy) {
        int32_t ny = *py + dy;
        int x0 = (int)(*px >> FP), x1 = x0 + w - 1;
        if (dy > 0) {
            int y = (int)((ny >> FP) + h - 1);
            int oldb = (int)((*py >> FP) + h - 1);
            int hit = 0;
            for (int x = x0; x <= x1; x += 6) {
                uint8_t f = nh_pflags(g, x, y);
                if (f & TF_SOLID) hit = 1;
                if ((f & TF_ONEWAY) && (oldb >> 4) < (y >> 4) && (y & 15) < 8) hit = 1;
            }
            uint8_t f = nh_pflags(g, x1, y);
            if (f & TF_SOLID) hit = 1;
            if ((f & TF_ONEWAY) && (oldb >> 4) < (y >> 4) && (y & 15) < 8) hit = 1;
            if (hit) {
                ny = ((int32_t)((y >> 4) * TILE - h)) * (1 << FP);
                contact |= 2;
            }
        } else {
            int y = (int)(ny >> FP);
            int hit = 0;
            for (int x = x0; x <= x1 + 5; x += 6) {
                int xx = x > x1 ? x1 : x;
                if (nh_solid_px(g, xx, y)) {
                    hit = 1;
                    if (is_hero && nh_tile(g, xx >> 4, y >> 4) == T_NUTBOX) {
                        g->map[y >> 4][xx >> 4] = 0;
                        g->events |= EV_BOX;
                        nh_effect(g, ET_POPNUT, (xx & ~15) + 4, (y & ~15) - 8, 0, -60);
                        nh_add_nuts(g, 3);
                    }
                }
            }
            if (hit) {
                ny = ((int32_t)(((y >> 4) + 1) * TILE)) * (1 << FP);
                contact |= 4;
            }
        }
        *py = ny;
    }
    return contact;
}

static int nh_overlap(int32_t ax, int32_t ay, int aw, int ah, int32_t bx, int32_t by, int bw, int bh) {
    int x0 = (int)(ax >> FP), y0 = (int)(ay >> FP), x1 = (int)(bx >> FP), y1 = (int)(by >> FP);
    return x0 < x1 + bw && x1 < x0 + aw && y0 < y1 + bh && y1 < y0 + ah;
}

/* the attack box of the hero, if the blade is out this tick */
static int nh_attack_box(const game_t *g, int32_t *ax, int32_t *ay, int *aw, int *ah) {
    const hero_t *h = &g->hero;
    if (h->attack <= 0 || h->dead) return 0;
    int active = h->hero == HERO_NUT ? (h->attack >= 2 && h->attack <= 7) : (h->attack >= 1 && h->attack <= 5);
    if (!active) return 0;
    int reach = h->hero == HERO_NUT ? 18 : 14;
    int cx = (int)(h->x >> FP) + h->w / 2;
    *aw = reach;
    *ah = h->hero == HERO_NUT ? 14 : 12;
    *ax = (int32_t)(h->dir ? cx - reach : cx) * (1 << FP);
    *ay = ((h->y >> FP) * (1 << FP)) + ((h->hero == HERO_NUT ? 4 : 0) * (1 << FP));
    return 1;
}

static void nh_hero_tick(game_t *g, uint32_t in, uint32_t pressed) {
    hero_t *h = &g->hero;
    int nut = h->hero == HERO_NUT;
    if (h->dead) {
        h->vy = (int16_t)(h->vy + 9);
        h->y += h->vy;
        if (--h->dead_t <= 0) {
            if (g->lives > 0) --g->lives;
            if (g->lives == 0) {
                g->over = 1;
                g->events |= EV_GAMEOVER;
                return;
            }
            /* back to the last candle; the mice come back too */
            for (int i = 0; i < MAX_ENT; ++i) {
                if (nh_is_enemy(g->e[i].type) || g->e[i].type == ET_CHEESE || g->e[i].type >= ET_WAVE)
                    nh_drop_ent(g, &g->e[i]);
            }
            h->hearts = 3;
            nh_hero_place(g, g->check_x, g->check_y);
            g->boss_lock = 0;
            g->shake = g->flash = 0;
            g->cam_x = (int32_t)(h->x >> FP) - 120;
            if (g->cam_x < 0) g->cam_x = 0;
        }
        return;
    }
    if (h->hurt > 0) --h->hurt;
    if (h->invinc > 0) --h->invinc;
    int maxv = nut ? 40 : 46;
    int acc = h->on_ground ? 6 : 4;
    if (h->attack > 0) {
        --h->attack;
        if (h->on_ground) maxv = 14;
    }
    if (h->hurt > 30) in &= ~(IN_LEFT | IN_RIGHT);
    if (in & IN_LEFT) {
        h->vx = (int16_t)(h->vx - acc < -maxv ? -maxv : h->vx - acc);
        if (h->attack <= 0) h->dir = 1;
    } else if (in & IN_RIGHT) {
        h->vx = (int16_t)(h->vx + acc > maxv ? maxv : h->vx + acc);
        if (h->attack <= 0) h->dir = 0;
    } else {
        int f = h->on_ground ? 6 : 2;
        if (h->vx > f) h->vx = (int16_t)(h->vx - f);
        else if (h->vx < -f) h->vx = (int16_t)(h->vx + f);
        else h->vx = 0;
    }
    if (h->vx > maxv) h->vx = (int16_t)(h->vx - 6);
    if (h->vx < -maxv) h->vx = (int16_t)(h->vx + 6);

    /* jump: buffered presses, a little coyote time, Murr's second jump */
    if (pressed & IN_JUMP) h->jump_buf = 5;
    if (h->jump_buf > 0) --h->jump_buf;
    if (h->coyote > 0) --h->coyote;
    if (h->jump_buf > 0) {
        if (h->on_ground || h->coyote > 0) {
            h->vy = (int16_t)(nut ? -150 : -142);
            h->on_ground = 0;
            h->coyote = 0;
            h->jump_buf = 0;
            h->jump_held = 1;
            h->riding = -1;
            h->air_jumps = nut ? 0 : 1;
            g->events |= EV_JUMP;
        } else if (h->air_jumps > 0 && (pressed & IN_JUMP)) {
            --h->air_jumps;
            h->vy = -122;
            h->jump_buf = 0;
            h->jump_held = 1;
            g->events |= EV_DOUBLE;
            nh_effect(g, ET_PUFF, (int)(h->x >> FP) + h->w / 2 - 6, (int)(h->y >> FP) + h->h - 6, 0, 0);
        }
    }
    if (!(in & IN_JUMP)) {
        if (h->jump_held && h->vy < -44) h->vy = -44;
        h->jump_held = 0;
    }
    if ((pressed & IN_ATTACK) && h->attack <= 0) {
        h->attack = nut ? 10 : 7;
        g->events |= EV_SLASH;
    }

    /* gravity and movement */
    h->vy = (int16_t)(h->vy + 11);
    if (h->vy > 144) h->vy = 144;
    int was_ground = h->on_ground;
    int dx = h->vx;
    if (h->riding >= 0) {
        ent_t *p = &g->e[h->riding];
        if (p->type == ET_RAFT || p->type == ET_SWAN || p->type == ET_LIFT) {
            dx += p->vx;
            h->y = p->y - ((int32_t)h->h * (1 << FP));
            if (h->vy > 0) h->vy = 0;
        } else {
            h->riding = -1;
        }
    }
    int c = nh_move_box(g, &h->x, &h->y, h->w, h->h, dx, 0, 1);
    if (c & 1) h->vx = 0;
    c = nh_move_box(g, &h->x, &h->y, h->w, h->h, 0, h->vy, 1);
    h->on_ground = 0;
    if (c & 2) {
        if (h->vy > 100) g->events |= EV_LAND;
        h->vy = 0;
        h->on_ground = 1;
        h->air_jumps = nut ? 0 : 1;
    } else if (h->vy >= 0) {
        /* resting exactly on a surface: a sub-pixel fall is no take-off */
        int bot = (int)(h->y >> FP) + h->h;
        if ((bot & 15) == 0) {
            int x0 = (int)(h->x >> FP) + 1, x1 = (int)(h->x >> FP) + h->w - 2;
            if ((nh_pflags(g, x0, bot) | nh_pflags(g, x1, bot)) & (TF_SOLID | TF_ONEWAY)) {
                h->vy = 0;
                h->on_ground = 1;
                h->air_jumps = nut ? 0 : 1;
            }
        }
    }
    if (c & 4) h->vy = 20;
    /* standing on a mover */
    if (h->vy >= 0) {
        int found = -1;
        for (int i = 0; i < MAX_ENT; ++i) {
            ent_t *p = &g->e[i];
            if (p->type != ET_RAFT && p->type != ET_SWAN && p->type != ET_LIFT) continue;
            int hx = (int)(h->x >> FP), hb = (int)((h->y >> FP) + h->h);
            int px = (int)(p->x >> FP), py = (int)(p->y >> FP);
            if (hx + h->w > px && hx < px + p->w && hb >= py - 2 && hb <= py + 8) {
                found = i;
                h->y = p->y - ((int32_t)h->h * (1 << FP));
                h->vy = 0;
                h->on_ground = 1;
            }
        }
        h->riding = (int8_t)found;
    } else {
        h->riding = -1;
    }
    if (was_ground && !h->on_ground && h->vy >= 0) h->coyote = 4;
    if (h->on_ground && h->riding < 0) {
        g->safe_x = h->x;
        g->safe_y = h->y;
    }
    if (h->vx != 0 && h->on_ground) h->walk = (uint16_t)(h->walk + (h->vx < 0 ? -h->vx : h->vx));

    /* the stage: hazards, water, pits */
    int cx = (int)(h->x >> FP) + h->w / 2;
    int by = (int)(h->y >> FP) + h->h - 1;
    uint8_t f = nh_pflags(g, cx, by) | nh_pflags(g, cx, by - h->h / 2);
    if (f & TF_WATER) {
        nh_fall_death(g, 1);
        return;
    }
    if (f & TF_HAZARD) nh_hurt(g);
    if ((h->y >> FP) > 13 * TILE + 8) {
        nh_fall_death(g, 0);
        return;
    }
    /* the attack breaks nut boxes */
    int32_t ax, ay;
    int aw, ah;
    if (nh_attack_box(g, &ax, &ay, &aw, &ah)) {
        int tx = (int)((ax >> FP) + (h->dir ? 0 : aw - 1)) >> 4;
        int ty = (int)((ay >> FP) + ah / 2) >> 4;
        if (nh_tile(g, tx, ty) == T_NUTBOX) {
            g->map[ty][tx] = 0;
            g->events |= EV_BOX;
            nh_effect(g, ET_POPNUT, tx * TILE + 4, ty * TILE, 0, -60);
            nh_add_nuts(g, 3);
        }
    }
    /* the boss arena */
    if (!g->boss_lock && g->boss_hp > 0 && (h->x >> FP) > g->arena_x + 40) {
        g->boss_lock = 1;
        g->boss_t = 0;
        g->events |= EV_BOSS;
        for (int i = 0; i < MAX_ENT; ++i) {
            if (g->e[i].type != ET_KING) continue;     /* he greets the hero with a roar */
            g->e[i].state = KS_ROAR;
            g->e[i].timer = 75;
            g->e[i].dir = 1;
            g->shake = 30;
            g->flash = 8;
            g->phase_t = 1000;
            g->events |= EV_ROAR;
        }
    }
}

/* ---- the mice and the rest -------------------------------------------------- */

static int nh_ground_ahead(const game_t *g, const ent_t *e) {
    int px = (int)(e->x >> FP) + (e->dir ? -2 : e->w + 1);
    int py = (int)(e->y >> FP) + e->h + 2;
    return (nh_pflags(g, px, py) & (TF_SOLID | TF_ONEWAY)) != 0;
}

/* a repeatable random number for the battle: every run of the same play is the same */
static int nh_rand(const game_t *g, int salt, int n) {
    uint32_t r = (g->tick * 2654435761u) ^ ((uint32_t)salt * 1103515245u);
    r = (r ^ (r >> 15)) * 2246822519u;
    return (int)((r >> 8) % (uint32_t)n);
}

/* his soldiers vanish in puffs of flour */
static void nh_rout(game_t *g) {
    for (int i = 0; i < MAX_ENT; ++i) {
        ent_t *e = &g->e[i];
        if (!((nh_is_enemy(e->type) && !nh_is_boss(e->type)) || e->type == ET_CHEESE || e->type == ET_WAVE ||
              e->type == ET_DEBRIS)) continue;
        int px = (int)(e->x >> FP), py = (int)(e->y >> FP);
        nh_kill_ent(g, e);
        nh_effect(g, ET_PUFF, px, py, 0, 0);
    }
}

/* Blows land while he walks or is dazed; in a leap or a charge they glance off. */
static int nh_king_open(const ent_t *e) { return e->state == KS_PROWL || e->state == KS_DAZED; }

static void nh_king_hit(game_t *g, ent_t *e) {
    if (!nh_king_open(e) || !g->boss_lock) return;
    int kx = (int)(e->x >> FP), ky = (int)(e->y >> FP);
    if (g->boss_hp > 0) --g->boss_hp;
    e->state = KS_STRUCK;
    e->timer = 24;
    g->events |= EV_BOSSHIT;
    if (g->boss_hp & 1u) {              /* the first blow cracks a crown, the second knocks it off */
        nh_effect(g, ET_SPARK, kx + 16, ky, 0, 0);
        nh_add_score(g, 200);
    } else {
        nh_effect(g, ET_CROWN, kx + (g->boss_hp / 2) * 6, ky - 14, (g->boss_hp & 2u) ? 30 : -30, -110);
        g->events |= EV_CROWN;
        nh_add_score(g, 800);
    }
    if (g->boss_hp == KING_HP2 || g->boss_hp == KING_HP3) {
        g->phase = g->boss_hp == KING_HP2 ? 1 : 2;
        g->phase_t = 0;
        g->boss_keep = g->boss_hp;
        e->state = KS_ROAR;
        e->timer = 70;
        e->range = 0;
        g->shake = 40;
        g->flash = 8;
        g->events |= EV_ROAR;
        nh_rout(g);
        ent_t *p = nh_new(g, ET_PLUM);  /* a sugar plum on the left ledge */
        if (p) {
            p->x = ((g->width - 16) * TILE + 2) * (1 << FP);
            p->y = (6 * TILE + 2) * (1 << FP);
            p->w = p->h = 12;
        }
    } else if (g->boss_hp == 0) {
        g->phase = 3;
        g->phase_t = 0;
        e->state = KS_DYING;
        e->timer = 120;
        g->shake = 120;
        g->flash = 10;
        g->events |= EV_ROAR;
        nh_rout(g);
    }
}

static ent_t *nh_summon(game_t *g, const ent_t *k, int type) {
    ent_t *m = nh_new(g, type);
    if (!m) return 0;
    m->w = type == ET_CAVALRY ? 20 : 12;
    m->h = type == ET_CAVALRY ? 14 : 13;
    m->x = k->x + (12 * (1 << FP));
    m->y = k->y + (20 * (1 << FP));
    m->hp = 1;
    m->dir = g->hero.x < k->x;
    m->timer = 30;
    return m;
}

/* The King's battle: he prowls towards the hero between attacks, and every
 * phase has its own round of them. Each attack can be seen coming, and a
 * charge into the wall leaves him dazed. */
static void nh_king_tick(game_t *g, ent_t *e, int hx, int ex) {
    /* three rounds of four attacks */
    enum { K_LEAP, K_CALL, K_CHEESE, K_CHARGE, K_RAIN };
    static const uint8_t round_of[3][4] = {{K_LEAP, K_CALL, K_LEAP, K_CHEESE},
                                           {K_RAIN, K_CHARGE, K_CALL, K_LEAP},
                                           {K_CHARGE, K_LEAP, K_RAIN, K_CHEESE}};
    int ph = g->phase > 2 ? 2 : g->phase;
    int32_t lo = (g->arena_x + 6) * (1 << FP), hi = (g->arena_x + VIEW_W - 22 - e->w) * (1 << FP);
    int floor_y = 0;
    while (floor_y < 13 && !(nh_flags(g, (g->arena_x >> 4) + 10, floor_y) & TF_SOLID)) ++floor_y;
    int32_t ground = (floor_y * TILE - e->h) * (1 << FP);
    int dx = 0;
    if (g->boss_t < 60000) ++g->boss_t;
    if (g->phase_t < 60000) ++g->phase_t;
    if (e->timer > 0) --e->timer;
    switch (e->state) {
    case KS_PROWL:
        e->dir = hx < ex;
        if (hx - ex > 14 || hx - ex < -14) dx = (e->dir ? -1 : 1) * (12 + ph * 5);
        if (e->timer > 0 || e->vy) break;
        switch (round_of[ph][e->range++ & 3]) {
        case K_LEAP:
            e->state = KS_LEAP;
            e->vy = -150;
            break;
        case K_CALL:
            nh_summon(g, e, ph == 0 ? ((e->range & 4) ? ET_GRENADIER : ET_MOUSE) : ET_CAVALRY);
            if (ph == 0) nh_summon(g, e, ET_MOUSE);
            g->events |= EV_CHARGE;
            e->timer = 45;
            break;
        case K_CHEESE:
            for (int k = 0; k < 3 + ph; ++k) {
                ent_t *c = nh_new(g, ET_CHEESE);
                if (!c) break;
                c->x = e->x + (16 * (1 << FP));
                c->y = e->y - (8 * (1 << FP));
                int d = hx - ex;
                c->vx = (int16_t)((d > 130 ? 130 : (d < -130 ? -130 : d)) / 3 + (k - 1) * 16);
                c->vy = (int16_t)(-105 - k * 8);
                c->w = c->h = 7;
                c->timer = 90;
            }
            g->events |= EV_THROW;
            e->timer = 45 - ph * 8;
            break;
        case K_CHARGE:
            e->state = KS_AIM;
            e->timer = (int16_t)(26 - ph * 4);
            g->events |= EV_CHARGE;
            break;
        default:        /* K_RAIN: he stamps, and the ceiling comes down */
            g->shake = 24;
            g->events |= EV_QUAKE;
            for (int k = 0; k < 3 + ph; ++k) {
                ent_t *d = nh_new(g, ET_DEBRIS);
                if (!d) break;
                int px = k == 0 ? hx - 6 : (int)g->arena_x + 10 + nh_rand(g, k, VIEW_W - 50);
                d->x = px * (1 << FP);
                d->y = CAM_Y * (1 << FP);
                d->w = d->h = 12;
                d->timer = (int16_t)(24 + k * 9);
            }
            e->timer = 50;
            break;
        }
        break;
    case KS_STRUCK:
        dx = hx < ex ? 14 : -14;
        if (e->timer <= 0) {
            e->state = KS_PROWL;
            e->timer = 0;               /* and he answers at once */
        }
        break;
    case KS_ROAR:
        if (e->timer > 0) break;
        e->state = KS_PROWL;
        e->timer = 10;
        if (ph == 2) {                  /* Mary's slipper, from the right ledge */
            ent_t *p = nh_new(g, ET_SLIPPER);
            if (p) {
                p->x = (g->width - 6) * TILE * (1 << FP);
                p->y = (5 * TILE) * (1 << FP);
                p->w = 12;
                p->h = 6;
                p->timer = 90;
                g->events |= EV_THROW;
            }
        }
        break;
    case KS_AIM:
        e->dir = hx < ex;
        if (e->timer <= 0) {
            e->state = KS_CHARGE;
            e->timer = 70;
        }
        break;
    case KS_CHARGE:
        dx = (e->dir ? -1 : 1) * (44 + ph * 6);
        if (e->timer <= 0) {
            e->state = KS_PROWL;
            e->timer = 20;
        }
        break;
    case KS_LEAP:
        dx = (hx < ex ? -1 : 1) * (hx - ex > 8 || hx - ex < -8 ? 22 + ph * 5 : 0);
        break;
    case KS_DAZED:
        if (e->timer <= 0) {
            e->state = KS_PROWL;
            e->timer = 12;
        }
        break;
    case KS_DYING: {
        int kx = (int)(e->x >> FP), ky = (int)(e->y >> FP);
        if (e->timer % 5 == 0)
            nh_effect(g, e->timer % 10 ? ET_SPARK : ET_PUFF, kx - 8 + nh_rand(g, 1, 52), ky - 8 + nh_rand(g, 2, 48), 0, 0);
        if (e->timer % 30 == 0 && e->timer > 0) {
            g->flash = 6;
            g->events |= EV_QUAKE;
        }
        if (e->timer > 0) break;
        for (int k = 0; k < 8; ++k)
            nh_effect(g, ET_PUFF, kx + (k % 4) * 10, ky + (k / 4) * 20, 0, 0);
        for (int k = 0; k < 7; ++k)     /* the seven crowns are the hero's */
            nh_effect(g, ET_CROWN, kx + 16, ky + 8, (k - 3) * 16, -130 + (k & 1) * 20);
        nh_add_score(g, 10000);
        g->flash = 10;
        g->shake = 20;
        g->events |= EV_BOSSDOWN | EV_CLEAR;
        g->cleared = 1;
        nh_kill_ent(g, e);
        return;
    }
    default:
        break;
    }
    e->x += dx;
    if (e->x < lo || e->x > hi) {
        e->x = e->x < lo ? lo : hi;
        if (e->state == KS_CHARGE) {    /* into the wall */
            e->state = KS_DAZED;
            e->timer = 40;
            g->shake = 14;
            g->events |= EV_QUAKE;
        }
    }
    e->vy = (int16_t)(e->vy + 11 > 140 ? 140 : e->vy + 11);
    e->y += e->vy;
    if (e->y >= ground) {
        e->y = ground;
        e->vy = 0;
        if (e->state == KS_LEAP) {      /* a royal landing: a shock wave each way */
            e->state = KS_PROWL;
            e->timer = (int16_t)(36 - ph * 8);
            g->shake = 12;
            g->events |= EV_QUAKE;
            for (int k = 0; k < 2; ++k) {
                ent_t *w = nh_new(g, ET_WAVE);
                if (!w) break;
                w->x = e->x + ((k ? -8 : 34) * (1 << FP));
                w->y = (floor_y * TILE - 9) * (1 << FP);
                w->w = 12;
                w->h = 9;
                w->dir = (uint8_t)k;
                w->vx = (int16_t)(k ? -40 : 40);
                w->timer = 80;
            }
        }
    }
}

static void nh_enemy_hit(game_t *g, ent_t *e, int stomp) {
    if (e->type == ET_KING) {
        nh_king_hit(g, e);
        return;
    }
    if (nh_is_boss(e->type)) {
        if (e->timer > 0 && e->state == 2) return;     /* still reeling */
        if (g->boss_hp > 0) --g->boss_hp;
        e->state = 2;
        e->timer = 36;
        g->events |= EV_BOSSHIT;
        nh_effect(g, ET_PUFF, (int)(e->x >> FP) + 6, (int)(e->y >> FP) + 4, 0, 0);
        nh_add_score(g, 500);
        if (g->boss_hp == 0) {
            g->events |= EV_BOSSDOWN | EV_CLEAR;
            nh_add_score(g, 5000);
            for (int k = 0; k < 6; ++k)
                nh_effect(g, ET_PUFF, (int)(e->x >> FP) + k * 5, (int)(e->y >> FP) + (k * 7) % 30, 0, 0);
            nh_kill_ent(g, e);
            g->cleared = 1;
        }
        return;
    }
    if (e->hp > 1 && !stomp) {
        --e->hp;
        e->vx = (int16_t)(e->dir ? 40 : -40);
        e->timer = 10;
        e->state = 3;
        return;
    }
    static const uint16_t pts[] = {0, 100, 200, 150, 150};
    nh_add_score(g, e->type == ET_CAVALRY ? 250u : (e->type <= ET_FLY ? pts[e->type] : 50u));
    ++g->kills;
    g->events |= stomp ? EV_STOMP : EV_KILL;
    nh_effect(g, ET_PUFF, (int)(e->x >> FP), (int)(e->y >> FP), 0, 0);
    nh_kill_ent(g, e);
}

static void nh_ent_tick(game_t *g, ent_t *e, int idx) {
    hero_t *h = &g->hero;
    int hx = (int)(h->x >> FP) + h->w / 2;
    int ex = (int)(e->x >> FP) + e->w / 2;
    ++e->anim;
    switch (e->type) {
    case ET_MOUSE: case ET_GRENADIER: case ET_HOPPER: case ET_CAVALRY: {
        if (e->state == 3) {            /* knocked back */
            nh_move_box(g, &e->x, &e->y, e->w, e->h, e->vx, 0, 0);
            e->vx = (int16_t)(e->vx * 3 / 4);
            if (--e->timer <= 0) e->state = 0;
        } else if (e->type == ET_GRENADIER && e->state == 1) {
            if (--e->timer == 8) {
                ent_t *c = nh_new(g, ET_CHEESE);
                if (c) {
                    c->x = e->x + ((e->dir ? -2 : e->w) * (1 << FP));
                    c->y = e->y;
                    int d = hx - ex;
                    if (d > 120) d = 120;
                    if (d < -120) d = -120;
                    c->vx = (int16_t)(d / 3);
                    c->vy = -110;
                    c->w = 7;
                    c->h = 7;
                    c->timer = 90;
                    g->events |= EV_THROW;
                }
            }
            if (e->timer <= 0) {
                e->state = 0;
                e->timer = 60 + (idx * 13) % 40;
            }
        } else {
            int speed = e->type == ET_GRENADIER ? 8 : 13;
            if (e->type == ET_CAVALRY) {
                /* the cavalry trots, and charges when it sees a hero ahead */
                int d = hx - ex, ahead = e->dir ? -d : d;
                int dy = (int)(h->y >> FP) + h->h - ((int)(e->y >> FP) + e->h);
                if (e->state != 1 && ahead > 0 && ahead < 150 && dy > -40 && dy < 24 && --e->timer <= 0) {
                    e->state = 1;
                    e->timer = 40;
                    g->events |= EV_CHARGE;
                }
                if (e->state == 1 && --e->timer <= 0) {
                    e->state = 0;
                    e->timer = 50;
                }
                speed = e->state == 1 ? 30 : 9;
            }
            if (e->type == ET_HOPPER && e->vy == 0 && --e->timer <= 0) {
                e->vy = -120;
                e->dir = hx < ex;
                e->timer = 40 + (idx * 7) % 30;
            }
            int dx = e->dir ? -speed : speed;
            if (e->type == ET_HOPPER && e->vy == 0) dx = 0;
            int c = nh_move_box(g, &e->x, &e->y, e->w, e->h, dx, 0, 0);
            if ((c & 1) || (e->vy == 0 && e->type != ET_HOPPER && !nh_ground_ahead(g, e))) e->dir ^= 1;
            if (e->type == ET_GRENADIER) {
                int d = hx - ex;
                if (--e->timer <= 0 && d > -150 && d < 150) {
                    e->state = 1;
                    e->timer = 24;
                    e->dir = d < 0;
                }
            }
        }
        e->vy = (int16_t)(e->vy + 11);
        if (e->vy > 140) e->vy = 140;
        int c = nh_move_box(g, &e->x, &e->y, e->w, e->h, 0, e->vy, 0);
        if (c & 2) e->vy = 0;
        if ((e->y >> FP) > 13 * TILE + 16 || (nh_pflags(g, ex, (int)(e->y >> FP) + e->h - 2) & TF_WATER)) {
            nh_kill_ent(g, e);
            return;
        }
        break;
    }
    case ET_FLY: {
        int t = e->anim;
        int target = hx - ex;
        e->vx = (int16_t)(target > 0 ? 10 : -10);
        e->dir = target < 0;
        e->x += e->vx;
        static const int8_t wave[16] = {0, 3, 6, 8, 9, 8, 6, 3, 0, -3, -6, -8, -9, -8, -6, -3};
        e->y = e->y0 + ((int32_t)wave[(t >> 1) & 15] * (2 * (1 << FP)));
        break;
    }
    case ET_QUEEN: {
        /* Dame Mouserinks: she hops at the hero and calls her seven sons */
        if (!g->boss_lock) break;
        if (e->timer > 0) --e->timer;
        if (e->state == 2 && e->timer <= 0) e->state = 0;
        if (e->state == 0) {
            int dx = e->vy ? (e->dir ? -22 : 22) : (e->dir ? -8 : 8);
            if (g->boss_hp <= 2) dx = dx * 3 / 2;
            int c = nh_move_box(g, &e->x, &e->y, e->w, e->h, dx, 0, 0);
            if (c & 1) e->dir ^= 1;
            if ((e->anim % 48) == 0 && e->vy == 0) {
                e->vy = -130;
                e->dir = hx < ex;
            }
            if ((e->anim % 100) == 60) {
                ent_t *m = nh_new(g, ET_MOUSE);
                if (m) {
                    m->x = e->x;
                    m->y = e->y + (16 * (1 << FP));
                    m->w = 12;
                    m->h = 13;
                    m->hp = 1;
                    m->dir = hx < ex;
                    m->timer = 30;
                }
            }
        }
        e->vy = (int16_t)(e->vy + 11);
        if (e->vy > 140) e->vy = 140;
        int c = nh_move_box(g, &e->x, &e->y, e->w, e->h, 0, e->vy, 0);
        if (c & 2) {
            if (e->vy > 100) g->events |= EV_LAND;
            e->vy = 0;
        }
        break;
    }
    case ET_KING:
        if (g->boss_lock) nh_king_tick(g, e, hx, ex);
        if (e->type == ET_NONE) return;
        break;
    case ET_WAVE:
        e->x += e->vx;
        if (--e->timer <= 0 || nh_solid_px(g, (int)(e->x >> FP) + 6, (int)(e->y >> FP) + 4) ||
            (e->x >> FP) < g->arena_x - 16) {
            e->type = ET_NONE;
            return;
        }
        break;
    case ET_DEBRIS:
        if (e->timer > 0) {             /* it glitters up there before it falls */
            --e->timer;
            return;
        }
        e->vy = (int16_t)(e->vy + 7 > 96 ? 96 : e->vy + 7);
        e->y += e->vy;
        if (nh_solid_px(g, (int)(e->x >> FP) + 6, (int)(e->y >> FP) + 11)) {
            nh_effect(g, ET_PUFF, (int)(e->x >> FP), (int)(e->y >> FP), 0, 0);
            e->type = ET_NONE;
            if (g->shake < 4) g->shake = 4;
            g->events |= EV_LAND;
            return;
        }
        break;
    case ET_SLIPPER: {
        const ent_t *k = 0;
        for (int i = 0; i < MAX_ENT; ++i) if (g->e[i].type == ET_KING) k = &g->e[i];
        if (!k || --e->timer <= 0) {
            e->type = ET_NONE;
            return;
        }
        int dx = (int)(k->x >> FP) + 14 - (int)(e->x >> FP), dy = (int)(k->y >> FP) + 2 - (int)(e->y >> FP);
        e->x += dx > 4 ? 64 : (dx < -4 ? -64 : 0);
        e->y += dy > 3 ? 40 : (dy < -3 ? -40 : 0);
        if (dx <= 6 && dx >= -6 && dy <= 6 && dy >= -6) {
            ent_t *king = &g->e[k - g->e];
            nh_effect(g, ET_PUFF, (int)(e->x >> FP), (int)(e->y >> FP), 0, 0);
            e->type = ET_NONE;
            if (king->state != KS_DYING) {
                king->state = KS_DAZED;
                king->timer = 75;
            }
            g->flash = 6;
            g->events |= EV_BOSSHIT;
        }
        return;
    }
    case ET_CHEESE: {
        e->vy = (int16_t)(e->vy + 9);
        e->x += e->vx;
        e->y += e->vy;
        if (--e->timer <= 0 || nh_solid_px(g, (int)(e->x >> FP) + 3, (int)(e->y >> FP) + 3)) {
            nh_effect(g, ET_SPARK, (int)(e->x >> FP), (int)(e->y >> FP), 0, 0);
            e->type = ET_NONE;
            return;
        }
        break;
    }
    case ET_RAFT: case ET_SWAN: {
        int t = e->anim % 240;
        int pos = t < 120 ? t : 240 - t;      /* 0..120 */
        int32_t nx = e->x0 + ((int32_t)(pos * e->range / 120) * (1 << FP));
        e->vx = (int16_t)(nx - e->x);
        e->x = nx;
        break;
    }
    case ET_LIFT: {
        int t = e->anim % 180;
        int pos = t < 90 ? t : 180 - t;
        int32_t ny = e->y0 - ((int32_t)(pos * e->range / 90) * (1 << FP));
        e->vy = (int16_t)(ny - e->y);
        e->vx = 0;
        e->y = ny;
        break;
    }
    case ET_CROWN: case ET_POPNUT:
        e->vy = (int16_t)(e->vy + 8);
        e->x += e->vx;
        e->y += e->vy;
        if (--e->timer <= 0) e->type = ET_NONE;
        return;
    case ET_PUFF: case ET_SPARK:
        if (--e->timer <= 0) e->type = ET_NONE;
        return;
    default:
        break;
    }

    /* contact with the hero */
    if (h->dead || g->cleared) return;
    int hit = nh_overlap(h->x, h->y, h->w, h->h, e->x, e->y, e->w, e->h);
    switch (e->type) {
    case ET_MOUSE: case ET_GRENADIER: case ET_HOPPER: case ET_FLY: case ET_KING: case ET_CAVALRY:
    case ET_QUEEN: {
        int32_t ax, ay;
        int aw, ah;
        if (nh_attack_box(g, &ax, &ay, &aw, &ah) && nh_overlap(ax, ay, aw, ah, e->x, e->y, e->w, e->h) &&
            (e->type != ET_KING || nh_king_open(e))) {
            if (!nh_is_boss(e->type) || e->state != 2) nh_enemy_hit(g, e, 0);
            return;
        }
        if (!hit) break;
        if (h->invinc > 0) {
            if (!nh_is_boss(e->type)) nh_enemy_hit(g, e, 0);
            return;
        }
        int hb = (int)(h->y >> FP) + h->h;
        int et = (int)(e->y >> FP);
        if (h->vy > 20 && hb - et < (nh_is_boss(e->type) ? 10 : 8)) {
            h->vy = (int16_t)((h->jump_held) ? -150 : -100);
            nh_enemy_hit(g, e, 1);
            return;
        }
        if (e->type == ET_KING && (e->state == KS_STRUCK || e->state == KS_DAZED || e->state == KS_DYING)) break;
        nh_hurt(g);
        break;
    }
    case ET_WAVE: case ET_DEBRIS:
        if (hit) nh_hurt(g);
        break;
    case ET_CHEESE: {
        int32_t ax, ay;
        int aw, ah;
        if (nh_attack_box(g, &ax, &ay, &aw, &ah) && nh_overlap(ax, ay, aw, ah, e->x, e->y, e->w, e->h)) {
            nh_add_score(g, 10);
            nh_effect(g, ET_SPARK, (int)(e->x >> FP), (int)(e->y >> FP), 0, 0);
            e->type = ET_NONE;
            return;
        }
        if (hit) {
            nh_hurt(g);
            e->type = ET_NONE;
        }
        break;
    }
    case ET_WALNUT:
        if (hit) {
            nh_add_nuts(g, 1);
            g->events |= EV_NUT;
            nh_effect(g, ET_SPARK, (int)(e->x >> FP), (int)(e->y >> FP), 0, 0);
            nh_kill_ent(g, e);
        }
        break;
    case ET_GOLDNUT:
        if (hit) {
            nh_add_score(g, 1000);
            h->invinc = 240;
            g->events |= EV_GOLD;
            nh_kill_ent(g, e);
        }
        break;
    case ET_PLUM:
        if (hit) {
            nh_add_score(g, 50);
            if (h->hearts < 3) ++h->hearts;
            g->events |= EV_PLUM;
            nh_kill_ent(g, e);
        }
        break;
    case ET_CANDLE:
        if (hit && e->state == 0) {
            e->state = 1;
            g->check_x = e->x - (2 * (1 << FP));
            g->check_y = e->y + ((16 - h->h) * (1 << FP));
            g->events |= EV_CHECK;
            nh_add_score(g, 100);
        }
        break;
    case ET_EXIT:
        /* touching the gate, or passing it (Murr may jump over it) */
        if ((hit || h->x > e->x + ((int32_t)e->w * (1 << FP))) && !g->cleared && !h->dead) {
            g->cleared = 1;
            g->events |= EV_CLEAR;
        }
        break;
    default:
        break;
    }
}

static void nh_camera(game_t *g) {
    hero_t *h = &g->hero;
    int32_t maxc = (int32_t)g->width * TILE - VIEW_W;
    int32_t target = (int32_t)(h->x >> FP) - 150 + (h->dir ? -30 : 30);
    if (g->boss_lock) {
        target = g->arena_x;
    }
    int32_t d = target - g->cam_x;
    if (d > 2 || d < -2) g->cam_x += d / 6 + (d > 0 ? 1 : -1);
    if (g->cam_x < 0) g->cam_x = 0;
    if (g->cam_x > maxc) g->cam_x = maxc;
    if (g->boss_lock && (h->x >> FP) < g->cam_x) h->x = (int32_t)g->cam_x * (1 << FP);
}

/* One tick of play. */
static void nh_tick(game_t *g, uint32_t in, uint32_t pressed) {
    g->events = 0;
    ++g->tick;
    if (g->over) return;
    if (g->cleared) {
        if (g->clear_timer < 255) ++g->clear_timer;
        in = 0;
        pressed = 0;
    } else {
        ++g->stage_ticks;
    }
    nh_hero_tick(g, in, pressed);
    for (int i = 0; i < MAX_ENT; ++i) {
        ent_t *e = &g->e[i];
        if (e->type == ET_NONE) continue;
        nh_ent_tick(g, e, i);
        if (e->type == ET_NONE) continue;
        int ex = (int)(e->x >> FP);
        if (!nh_is_boss(e->type) && (ex < g->cam_x - 96 || ex > g->cam_x + VIEW_W + 96)) nh_drop_ent(g, e);
    }
    if (g->shake > 0) --g->shake;
    if (g->flash > 0) --g->flash;
    if (g->cleared && g->phase == 3 && g->clear_timer % 4 == 0)     /* fireworks over the castle */
        nh_effect(g, ET_SPARK, (int)g->cam_x + 10 + nh_rand(g, 5, 290), 20 + nh_rand(g, 6, 90), 0, 0);
    nh_camera(g);
    nh_spawn_scan(g);
}

/* ---- the autopilot of the attract mode -------------------------------------- */

static uint32_t nh_autopilot(const game_t *g, uint32_t prev) {
    const hero_t *h = &g->hero;
    uint32_t in = IN_RIGHT;
    int hx = (int)(h->x >> FP), hy = (int)(h->y >> FP);
    int front = hx + h->w + 2;
    int feet = hy + h->h;
    int want_jump = 0;
    /* a wall ahead */
    if (nh_solid_px(g, front + 4, feet - 4) || nh_solid_px(g, front + 4, feet - 14)) want_jump = 1;
    /* a pit, water or a trap ahead */
    int gnd = 0;
    for (int dy = 0; dy < 40; dy += 8) {
        uint8_t f = nh_pflags(g, front + 10, feet + 2 + dy);
        if (f & (TF_WATER | TF_HAZARD)) break;
        if (f & (TF_SOLID | TF_ONEWAY)) { gnd = 1; break; }
    }
    if (!gnd) want_jump = 1;
    if (nh_pflags(g, front + 8, feet - 2) & TF_HAZARD) want_jump = 1;
    /* enemies */
    for (int i = 0; i < MAX_ENT; ++i) {
        const ent_t *e = &g->e[i];
        if (!nh_is_enemy(e->type) && e->type != ET_CHEESE) continue;
        int ex = (int)(e->x >> FP), ey = (int)(e->y >> FP);
        int d = ex - hx;
        if (d > -10 && d < 34 && ey + e->h > hy - 8 && ey < feet + 4) in |= IN_ATTACK;
        if (nh_is_boss(e->type) && d < 60) want_jump = (g->tick / 20) & 1;
        /* a charging horseman: jump over him */
        if (e->type == ET_CAVALRY && e->state == 1 && d > 0 && d < 70 && ey + e->h > hy) want_jump = 1;
    }
    /* how far is the other side of a gap? */
    int jumpable = 1;
    if (!gnd) {
        jumpable = 0;
        for (int d = 16; d <= 64 && !jumpable; d += 8)
            for (int dy = -24; dy < 24; dy += 8)
                if (nh_pflags(g, front + d, feet + dy) & (TF_SOLID | TF_ONEWAY)) { jumpable = 1; break; }
    }
    /* rafts, swans and lifts across a wide gap */
    int mv = -1, best = 1 << 30;
    for (int i = 0; i < MAX_ENT; ++i) {
        const ent_t *e = &g->e[i];
        if (e->type != ET_RAFT && e->type != ET_SWAN && e->type != ET_LIFT) continue;
        int ex = (int)(e->x >> FP);
        int d = ex + e->w - hx;
        if (d > 0 && d < 260 && d < best) { best = d; mv = i; }
    }
    if (h->riding >= 0) {
        /* aboard: stand still until firm ground is within a jump */
        in &= ~IN_RIGHT;
        want_jump = 0;
        for (int d = 0; d < 56; d += 4) {
            uint8_t f = 0;
            for (int dy = -6; dy < 34; dy += 8) f |= nh_pflags(g, front + d, feet + dy);
            if (f & TF_SOLID) {
                /* leave only while the mover goes our way, or a jump falls short */
                if (g->e[h->riding].vx >= 0 || d <= 4) in |= IN_RIGHT;
                if (d > 4 && g->e[h->riding].vx >= 0) want_jump = 1;
                break;
            }
        }
    } else if (!gnd && !jumpable && mv >= 0 && h->on_ground) {
        const ent_t *e = &g->e[mv];
        int ex = (int)(e->x >> FP);
        if (e->type == ET_LIFT) {
            /* a lift: board it when it is level with us */
            int ey = (int)(e->y >> FP);
            if (ex > front + 48 || ey < feet - 44 || ey > feet + 8 || e->vy > 0) { in &= ~IN_RIGHT; want_jump = 0; }
            else want_jump = 1;
        } else if (ex > front + 26 || ex + e->w < hx + 8 || e->vx < 0) {
            in &= ~IN_RIGHT;   /* wait at the edge for the raft to come */
            want_jump = 0;
            /* creeping up to the very edge meanwhile makes the jump aboard short */
            if ((nh_pflags(g, front + 3, feet + 2) & (TF_SOLID | TF_ONEWAY)) && h->vx < 12) in |= IN_RIGHT;
        }
    }
    /* the Mouse King: face him, strike when close, hop when he charges */
    if (g->boss_lock) {
        for (int i = 0; i < MAX_ENT; ++i) {
            const ent_t *e = &g->e[i];
            if (!nh_is_boss(e->type)) continue;
            int kc = (int)(e->x >> FP) + e->w / 2, hc = hx + h->w / 2;
            int d = kc - hc;
            in &= ~(IN_RIGHT | IN_LEFT);
            want_jump = 0;
            if (d > 26) in |= IN_RIGHT;
            else if (d < -26) in |= IN_LEFT;
            else in |= h->dir ? (d > 0 ? IN_RIGHT : 0) : (d < 0 ? IN_LEFT : 0);
            if (d > -40 && d < 40) in |= IN_ATTACK;
            if (e->state != 2 && d > -50 && d < 50 && e->vy == 0 && ((g->tick >> 3) % 5) == 0) want_jump = 1;
            if (e->type != ET_KING) continue;
            /* keep a sword's length away, and give him room when he roars or falls */
            if (d > -40 && d < 40 && e->state != KS_DAZED) {
                in &= ~(IN_RIGHT | IN_LEFT);
                if (h->dir != (d < 0)) in |= d < 0 ? IN_LEFT : IN_RIGHT;
                else if (d > -30 && d < 30) in |= d < 0 ? IN_RIGHT : IN_LEFT;
            }
            if (e->state == KS_ROAR || e->state == KS_DYING) {
                in &= ~(IN_RIGHT | IN_LEFT | IN_ATTACK);
                want_jump = 0;
                if (d > -70 && d < 70) in |= d < 0 ? IN_RIGHT : IN_LEFT;
            }
            if (e->state == KS_CHARGE && d > -90 && d < 90) want_jump = 1;
        }
        for (int i = 0; i < MAX_ENT; ++i) {
            const ent_t *e = &g->e[i];
            int d = (int)(e->x >> FP) - hx;
            if (e->type == ET_WAVE && (e->dir ? (d > 0 && d < 44) : (d < 0 && d > -44))) want_jump = 1;
        }
    }
    if (want_jump && h->on_ground) in |= IN_JUMP;
    if (!h->on_ground && (prev & IN_JUMP) && h->vy < 0) in |= IN_JUMP;
    if (in & IN_ATTACK) {
        if (prev & IN_ATTACK) in &= ~IN_ATTACK;
    }
    return in;
}

#endif
