/*
 * The whole cartridge on the workstation: flow, every stage played by the
 * autopilot, leaderboards and the party. With a directory argument it also
 * writes screenshots (PPM; tests/run_tests.sh converts them to PNG).
 */
#include "host/host_prg32.h"
#include "../src/nuthacker.c"
#include <stdlib.h>

static int failures, checks;
static const char *shots;
#define CHECK(c) do { ++checks; if (!(c)) { ++failures; printf("FAIL %s:%d %s (app %d)\n", __FILE__, __LINE__, #c, v.app); } } while (0)

static void frame(uint32_t buttons) {
    host_input = buttons;
    host_ms += 33;
    nuthacker_update();
    nuthacker_draw();
}
static void frames(uint32_t buttons, int n) { while (n--) frame(buttons); }
static void tap(uint32_t b) { frame(b); frames(0, 2); }

static void shot(const char *name) {
    if (!shots) return;
    char path[512];
    snprintf(path, sizeof path, "%s/%s.ppm", shots, name);
    FILE *f = fopen(path, "wb");
    if (!f) return;
    fprintf(f, "P6\n%d %d\n255\n", PRG32_GAME_W, PRG32_GAME_H);
    for (int y = 0; y < PRG32_GAME_H; ++y)
        for (int x = 0; x < PRG32_GAME_W; ++x) {
            uint16_t c = host_palette[host_fb[y][x]];
            unsigned char rgb[3] = {(unsigned char)(((c >> 11) & 31) * 255 / 31), (unsigned char)(((c >> 5) & 63) * 255 / 63),
                                    (unsigned char)((c & 31) * 255 / 31)};
            fwrite(rgb, 1, 3, f);
        }
    fclose(f);
}

/* the framebuffer must equal a fresh repaint: forget every row hash and draw again */
static long repaint_mismatch(void) {
    static uint8_t before[PRG32_GAME_H][PRG32_GAME_W];
    memcpy(before, host_fb, sizeof before);
    for (int i = 0; i < VIEW_H; ++i) v.row_hash[i] = 0;
    nuthacker_draw();
    long d = 0;
    for (int y = 0; y < PRG32_GAME_H; ++y)
        for (int x = 0; x < PRG32_GAME_W; ++x) d += before[y][x] != host_fb[y][x];
    return d;
}

static void autopilot_stage(int stage, int hero) {
    char name[32];
    v.prefs.hero = (uint8_t)hero;
    new_game(1, stage);
    game.hero.hero = (uint8_t)hero;
    nh_start_stage(&game, stage);   /* the demo of the last chapter would start at the arena */
    v.app = APP_PLAY;
    uint32_t prev = 0;
    int32_t maxx = 0;
    int t;
    for (t = 0; t < 30 * 240 && !game.cleared; ++t) {
        uint32_t in = nh_autopilot(&game, prev);
        nh_tick(&game, in, in & ~prev);
        prev = in;
        if (game.hero.x / 16 > maxx) maxx = game.hero.x / 16;
        if (t == 150 || t == 900) {
            nuthacker_draw();
            snprintf(name, sizeof name, "stage%d_%s_%d", stage + 1, hero ? "murr" : "nut", t);
            shot(name);
            long d = repaint_mismatch();
            if (d) printf("note: stage %d repaint mismatch %ld px\n", stage + 1, d);
            CHECK(d == 0);
        }
    }
    if (!game.cleared) {
        printf("  hero x=%d y=%d vx=%d vy=%d ground=%d dead=%d boss_hp=%d lock=%d\n", (int)(game.hero.x / 16), (int)(game.hero.y / 16),
               game.hero.vx, game.hero.vy, game.hero.on_ground, game.hero.dead, game.boss_hp, game.boss_lock);
        for (int i = 0; i < MAX_ENT; ++i)
            if (game.e[i].type) printf("    ent %d type %d x=%d y=%d st=%d hp=%d\n", i, game.e[i].type, (int)(game.e[i].x / 16), (int)(game.e[i].y / 16), game.e[i].state, game.e[i].hp);
    }
    CHECK(game.cleared);
    printf("stage %d %-4s: %s after %3d s, reached x=%4d of %4d, score %u, lives %d\n", stage + 1, hero ? "murr" : "nut",
           game.cleared ? "CLEARED" : "not cleared", t / 30, (int)maxx, game.width * 16, game.score, game.lives);
}

static ent_t *the_king(void) {
    for (int i = 0; i < MAX_ENT; ++i) if (game.e[i].type == ET_KING) return &game.e[i];
    return NULL;
}

/* The last battle blow by blow: seven crowns, three phases, Mary's slipper, a
 * defeat that keeps the phase, and a King who stays inside his arena. */
static void king_battle(void) {
    new_game(1, NUM_STAGES - 1);
    game.demo = 0;                  /* the hero can be hurt here */
    v.demo = 0;
    int crowns = 0, quakes = 0, slippers = 0, waves = 0, debris = 0, dazed = 0, died = 0;
    uint32_t prev = 0;
    for (int t = 0; t < 30 * 240 && !game.cleared; ++t) {
        uint32_t in = nh_autopilot(&game, prev);
        if (game.phase != 1 || died) game.hero.hearts = 3;
        else if (game.phase_t > 200 && !game.hero.dead) {       /* fall once, in the second phase */
            game.hero.hearts = 1;
            game.hero.hurt = 0;
            nh_hurt(&game);
            CHECK(game.hero.dead);
            died = 1;
        }
        int lives = game.lives;
        nh_tick(&game, in, in & ~prev);
        prev = in;
        if (game.lives < lives) {
            CHECK(game.boss_keep == KING_HP2 && !game.boss_lock);
        }
        if (game.events & EV_CROWN) ++crowns;
        if (game.events & EV_QUAKE) ++quakes;
        for (int i = 0; i < MAX_ENT; ++i) {
            waves += game.e[i].type == ET_WAVE;
            debris += game.e[i].type == ET_DEBRIS;
            slippers += game.e[i].type == ET_SLIPPER;
        }
        const ent_t *k = the_king();
        if (k && game.boss_lock) {
            int kx = (int)(k->x >> FP);
            dazed += k->state == KS_DAZED;
            if (kx < game.arena_x || kx + k->w > game.arena_x + VIEW_W) { CHECK(!"the King left his arena"); break; }
        }
        if (game.boss_lock && (game.phase_t == 30 || game.phase_t == 160 || game.boss_t == 30)) {
            char name[32];
            nuthacker_draw();
            snprintf(name, sizeof name, "king_p%d_%d", game.phase, game.boss_t == 30 ? 0 : game.phase_t);
            shot(name);
        }
        battle_light();
    }
    printf("king battle: %s, %d crowns, %d quakes, waves %d debris %d slipper %d dazed %d ticks, %d s\n",
           game.cleared ? "won" : "NOT won", crowns, quakes, waves, debris, slippers, dazed, game.boss_t / 30);
    CHECK(game.cleared && game.phase == 3);
    CHECK(crowns >= 7 && died && game.lives == 2);
    CHECK(quakes && slippers && waves && debris && dazed);
}

/* Every song, step by step: notes in range, each loops or ends when it should. */
static void songs_check(void) {
    for (int i = 0; i < SONG_COUNT; ++i) {
        static nh_music_t m;
        m = (nh_music_t){0};
        m.volume = 8;
        nh_music_play(&m, i);
        int steps = m.bars * MUSIC_STEPS, bad = 0, sounded = 0;
        for (int k = 0; k < steps; ++k) {
            const uint8_t *h = song_data + m.song_off + 4;
            for (int c = 0; c < m.voices; ++c) {
                int n = h[6] ? 0 : nh_value(h + NH_VOICE_HEADER + m.bar * 2, m.step);
                if (n >= 12) {
                    n += m.key + (c == 0 ? m.lead_key : 0);
                    if (n < 24 || n > 108) ++bad;
                    ++sounded;
                }
                h += NH_VOICE_HEADER + (h[6] ? 0 : m.bars * 2);
            }
            nh_music_step(&m);
        }
        CHECK(!bad && sounded > 20);
        CHECK(m.bar == 0 && m.step == 0 && m.playing == m.loop && m.finished == !m.loop);
    }
}

int main(int argc, char **argv) {
    shots = argc > 1 ? argv[1] : NULL;
    nuthacker_init();
    frames(0, 40);
    CHECK(v.app == APP_TITLE);
    shot("01_title");
    CHECK(repaint_mismatch() == 0);
    /* idle becomes the attract demo */
    frames(0, IDLE_TO_DEMO + 5);
    CHECK(v.app == APP_PLAY && v.demo);
    frames(0, 200);
    shot("02_demo");
    tap(PRG32_BTN_A);
    CHECK(v.app == APP_TITLE);

    /* a real game: card, play, pause */
    frames(0, 10);
    tap(PRG32_BTN_START);
    CHECK(v.app == APP_CARD);
    frames(0, 40);
    shot("03_card");
    tap(PRG32_BTN_A);
    CHECK(v.app == APP_PLAY && !v.demo);
    frames(PRG32_BTN_RIGHT, 60);
    for (int i = 0; i < 6; ++i) { frames(PRG32_BTN_RIGHT | PRG32_BTN_A, 12); frames(PRG32_BTN_RIGHT, 8); frames(PRG32_BTN_RIGHT | PRG32_BTN_B, 3); }
    shot("04_play");
    CHECK(game.hero.x / 16 > 100);
    tap(PRG32_BTN_START);
    CHECK(v.app == APP_PAUSE);
    shot("05_pause");
    tap(PRG32_BTN_START);
    CHECK(v.app == APP_PLAY);

    /* the party: two ghosts on the same stage give CAROL x2 */
    host_peers = 2;
    v.prefs.party = 1;
    net_join();
    frames(0, 10);
    CHECK(v.peer_count == 2);
    CHECK(game.carol);
    shot("06_party");

    /* clear tally */
    game.cleared = 1;
    game.clear_timer = 74;
    frames(0, 3);
    CHECK(v.app == APP_CLEAR);
    frames(0, 70);
    shot("07_clear");
    tap(PRG32_BTN_A);
    CHECK(v.app == APP_CARD && v.card_stage == 1);
    host_peers = 0;

    /* game over: the score reaches the local board and the Store */
    frames(0, 35);
    tap(PRG32_BTN_A);
    CHECK(v.app == APP_PLAY);
    game.score = 12345;
    game.over = 1;
    frames(0, 2);
    CHECK(v.app == APP_GAMEOVER);
    CHECK(host_submits == 1 && host_last_score == 12345);
    CHECK(host_syncs >= 1);
    CHECK(v.board.count == 1 && v.board.e[0].score == 12345);
    frames(0, 70);
    shot("08_gameover");
    tap(PRG32_BTN_A);
    CHECK(v.app == APP_BOARD);
    shot("09_board");
    host_peers = 3;
    tap(PRG32_BTN_RIGHT);
    shot("10_board_party");
    tap(PRG32_BTN_A);
    CHECK(host_boards == 1);
    host_peers = 0;
    tap(PRG32_BTN_B);
    CHECK(v.app == APP_TITLE);

    /* persistence: a new boot reads the board back */
    nuthacker_init();
    CHECK(v.board.count == 1 && v.board.e[0].score == 12345);

    /* the ending */
    new_game(0, NUM_STAGES - 1);
    v.app = APP_CLEAR;
    v.app_tick = 100;
    v.clear_bonus = v.clear_shown = 0;
    tap(PRG32_BTN_A);
    CHECK(v.app == APP_ENDING);
    frames(0, 100);
    shot("11_ending");
    /* then the credits, with the statement of independence, and the Hall of Nuts */
    tap(PRG32_BTN_A);
    CHECK(v.app == APP_CREDITS && v.text_count == 17);
    for (int i = 0; i < v.text_count; ++i) CHECK(v.text[i].x >= panel.x0);
    frames(0, 20);
    shot("14_credits");
    CHECK(repaint_mismatch() == 0);
    tap(PRG32_BTN_A);
    CHECK(v.app == APP_BOARD);
    to_title();
    v.menu = MENU_CREDITS;
    tap(PRG32_BTN_A);
    CHECK(v.app == APP_CREDITS);
    frames(0, 20);
    tap(PRG32_BTN_B);
    CHECK(v.app == APP_TITLE);
    v.menu = 0;
    songs_check();

    for (int s = 0; s < NUM_STAGES; ++s) autopilot_stage(s, s & 1);
    autopilot_stage(0, 1);
    autopilot_stage(NUM_STAGES - 1, 0);
    king_battle();
    /* the attract demo of the last chapter starts at the Mouse King and beats him */
    to_title();
    v.demo_stage = 2;
    new_game(1, NUM_STAGES - 1);
    int ticks = 0, beaten = 0;
    while (v.app == APP_PLAY && v.demo_stage == 2 && ticks < 30 * 80) {
        frame(0);
        ++ticks;
        if (game.cleared) beaten = 1;
        if (ticks == 200) shot("12_demo_boss");
        if (beaten && !game.boss_hp && ticks % 400 == 0) shot("13_demo_boss_down");
    }
    printf("demo boss: %s after %d s\n", beaten ? "beaten" : "NOT beaten", ticks / 30);
    CHECK(beaten);

    /* the Store icon: the Nutcracker in the Christmas-tree Wood */
    palette_stage(7);
    bg_stage(7);
    v.spr_count = 0;
    v.text_count = 0;
    panel.y0 = panel.y1 = 0;
    for (int i = 0; i < SNOW_N; ++i) v.snow_y[i] = -100;
    spr_add(SPR_NUT, 136, 70, 0, 0, 2);
    render(260, 0);
    shot("icon_src");
    printf("%d checks, %d failures; notes on %d\n", checks, failures, host_notes_on);
    return failures ? 1 : 0;
}
