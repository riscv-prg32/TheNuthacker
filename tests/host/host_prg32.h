/*
 * Host implementation of every PRG32 call The Nuthacker makes, so the unmodified
 * cartridge source (src/nuthacker.c) runs on the workstation. Declarations come
 * from the real PRG32 headers: a signature that differs is a compile error.
 * The framebuffer keeps palette indices, as the firmware's does.
 */
#ifndef NH_HOST_PRG32_H
#define NH_HOST_PRG32_H
#include <stdio.h>
#include <string.h>
#define NH_HOST 1
#include "prg32.h"

static uint8_t host_fb[PRG32_GAME_H][PRG32_GAME_W];
static uint16_t host_palette[256];
static uint32_t host_ms, host_input;
static uint64_t host_rect_calls, host_pixels;
static int host_notes_on, host_notes_off, host_submits, host_syncs, host_boards;
static uint32_t host_last_score;
static uint8_t host_save[9][512];
static uint32_t host_save_size[9];
static int host_peers; /* fake peers for party tests */

uint32_t prg32_ticks_ms(void) { return host_ms; }
uint32_t prg32_input_read(void) { return host_input; }
void prg32_palette_set(uint8_t index, uint16_t rgb565) { host_palette[index] = rgb565; }
void prg32_gfx_rect_indexed(int x, int y, int w, int h, uint8_t index) {
    ++host_rect_calls;
    for (int py = y; py < y + h; ++py)
        for (int px = x; px < x + w; ++px)
            if (px >= 0 && px < PRG32_GAME_W && py >= 0 && py < PRG32_GAME_H) { host_fb[py][px] = index; ++host_pixels; }
}
void prg32_audio_note_on_pan(uint8_t c, uint8_t i, uint8_t n, uint8_t v, int8_t p) { (void)c; (void)i; (void)n; (void)v; (void)p; ++host_notes_on; }
void prg32_audio_note_off(uint8_t c) { (void)c; ++host_notes_off; }
void prg32_band_set_colors(uint8_t b, uint16_t f, uint16_t g) { (void)b; (void)f; (void)g; }
void prg32_band_set_mode(uint8_t b, prg32_band_mode_t m) { (void)b; (void)m; }
static char host_band[2][64];
void prg32_band_set_text(uint8_t b, const char *t) { strncpy(host_band[b ? 1 : 0], t, 63); }

void prg32_multiplayer_init(void) {}
bool prg32_multiplayer_available(void) { return true; }
int prg32_multiplayer_join(const char *s, uint32_t f) { (void)s; (void)f; return 0; }
int prg32_multiplayer_leave(void) { return 0; }
void prg32_multiplayer_tick(void) {}
uint32_t prg32_multiplayer_local_player_id(void) { return 1; }
static prg32_player_state_t host_local;
int prg32_multiplayer_set_local_state(int16_t x, int16_t y, uint16_t s, uint16_t f) {
    host_local.x = x; host_local.y = y; host_local.sprite = s; host_local.flags = f; return 0;
}
int prg32_multiplayer_set_input(uint32_t i) { (void)i; return 0; }
int prg32_multiplayer_get_peer_count(void) { return host_peers; }
int prg32_multiplayer_get_peer(int i, prg32_player_state_t *o) {
    if (i >= host_peers) return -1;
    *o = host_local;
    o->player_id = 2 + (uint32_t)i;
    o->x = (int16_t)(o->x + 30 + 20 * i);
    o->sprite = (uint16_t)((o->sprite & ~0x8000u) | (i & 1 ? 0x8000u : 0));
    o->flags = (uint16_t)(1200 + 300 * i);
    return 0;
}

int prg32_save_write(uint32_t slot, uint32_t schema, const void *d, uint32_t n) {
    (void)schema;
    if (slot > 8 || n > 512) return -1;
    memcpy(host_save[slot], d, n); host_save_size[slot] = n; return 0;
}
int prg32_save_read(uint32_t slot, void *b, uint32_t cap) {
    if (slot > 8 || !host_save_size[slot]) return -1;
    uint32_t n = host_save_size[slot] < cap ? host_save_size[slot] : cap;
    memcpy(b, host_save[slot], n); return (int)n;
}
int prg32_score_player_get(char *o, size_t m) { strncpy(o, "CLARA", m); return 0; }
int prg32_score_player_prompt(void) { return 0; }
int prg32_score_submit_current_player(const char *g, uint32_t s) { (void)g; host_last_score = s; ++host_submits; return 0; }
int prg32_score_sync_remote(void) { ++host_syncs; return 0; }
int prg32_scoreboard_show(const char *g, const char *t) { (void)g; (void)t; ++host_boards; return 0; }
#endif
