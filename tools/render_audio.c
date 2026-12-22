/*
 * Plays the cartridge's own sequencer (src/nh_music.h) through a model of
 * PRG32's SID-like synthesizer (components/prg32_audio/audio_synth.c: the same
 * oscillators, envelope and filter, mono at 22050 Hz) and writes raw 16-bit PCM.
 * tools/render_audio.py compiles and drives it. A workstation tool: never part
 * of the cartridge.
 *
 *   render_audio song SECONDS TEMPO > pcm      render_audio sfx > pcm
 */
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include "instruments.inc"      /* INST[][5]: sample id, attack, decay, sustain, release */

#define RATE 22050
#define MASTER 96               /* the firmware's default master volume */

typedef struct {
    int on, wave, res, cut, state, a, d, s, r, vol;
    uint32_t phase, inc, thr, lfsr, level, step, sus;
    int32_t low, band;
} voice_t;
static voice_t V[8];
static long starts;

static uint32_t samples(int v) { return v ? (uint32_t)((uint64_t)RATE * (1u + (uint32_t)v * v * 2000u / 65025u) / 1000u) : 0; }
static void decay(voice_t *v) {
    uint32_t n = samples(v->d), dist = v->level > v->sus ? v->level - v->sus : 0;
    v->state = 2;
    v->step = n ? (dist + n - 1) / n : dist;
    if (!dist || !v->step) { v->level = v->sus; v->state = 3; }
}
static void note_on(int ch, int inst, int note, int vol) {
    static const uint32_t semi[12] = {535808, 567673, 601430, 637194, 675084, 715221, 757750, 802808, 850542, 901120, 954692, 1011457};
    voice_t *v = &V[ch];
    int id = INST[inst][0];
    ++starts;
    v->on = 1; v->wave = id & 3; v->res = (id >> 10) & 3; v->cut = (id >> 6) & 15;
    v->thr = (uint32_t)(((uint64_t)(((id >> 2) & 15) + 1) << 32) / 17u);
    v->inc = (uint32_t)((((uint64_t)semi[note % 12] << (note / 12)) << 16) / RATE);
    v->lfsr = 0x7ffff8; v->a = INST[inst][1]; v->d = INST[inst][2]; v->s = INST[inst][3]; v->r = INST[inst][4];
    v->sus = (uint32_t)v->s * 257u; v->vol = vol;
    v->state = 1;
    v->level = 0;
    v->phase = 0; v->low = v->band = 0;
    uint32_t n = samples(v->a);
    v->step = n ? (65535u + n - 1) / n : 65535u;
    if (!v->a) { v->level = 65535; decay(v); }
}
static void note_off(int ch) {
    voice_t *v = &V[ch];
    if (!v->on || v->state == 4) return;
    uint32_t n = samples(v->r);
    if (!n || !v->level) { v->on = 0; return; }
    v->state = 4;
    v->step = (v->level + n - 1) / n;
}
#define NH_NOTE_ON(ch, inst, note, vol, pan) ((void)(pan), note_on(ch, inst, note, vol))
#define NH_NOTE_OFF(ch) note_off(ch)
#include "../src/gen/music.inc"
#include "../src/nh_music.h"

static int32_t next(voice_t *v) {
    static const int fc[16] = {384, 512, 704, 960, 1280, 1696, 2208, 2848, 3616, 4512, 5536, 6688, 7936, 9280, 10752, 12288};
    static const int damp[4] = {32767, 24576, 16384, 8192};
    uint32_t old = v->phase;
    int32_t x;
    v->phase += v->inc;
    if (v->wave == 3 && v->phase < old)
        v->lfsr = ((v->lfsr << 1) & 0x7fffff) | (((v->lfsr >> 22) ^ (v->lfsr >> 17)) & 1);
    if (v->wave == 0) {
        uint32_t r = v->phase & 0x7fffffffu;
        if (v->phase >> 31) r = 0x7fffffffu - r;
        x = (int32_t)(r >> 15) - 32768;
    } else if (v->wave == 1) x = (int32_t)(v->phase >> 16) - 32768;
    else if (v->wave == 2) x = v->phase < v->thr ? 32767 : -32768;
    else x = (int32_t)((v->lfsr >> 7) & 0xffff) - 32768;
    if (v->state == 1) {
        if (v->level >= 65535 - v->step) { v->level = 65535; decay(v); } else v->level += v->step;
    } else if (v->state == 2) {
        if (v->level <= v->sus + v->step) { v->level = v->sus; v->state = 3; } else v->level -= v->step;
    } else if (v->state == 4) {
        if (v->level <= v->step) { v->level = 0; v->on = 0; } else v->level -= v->step;
    }
    x = (int32_t)(((int64_t)x * v->level) >> 16);
    v->low += (int32_t)(((int64_t)fc[v->cut] * v->band) >> 15);
    int32_t high = x - v->low - (int32_t)(((int64_t)damp[v->res] * v->band) >> 15);
    v->band += (int32_t)(((int64_t)fc[v->cut] * high) >> 15);
    return v->low > 32767 ? 32767 : (v->low < -32768 ? -32768 : v->low);
}

int main(int argc, char **argv) {
    static nh_music_t m;
    int sfx = argc > 1 && !strcmp(argv[1], "sfx");
    int seconds = argc > 2 ? atoi(argv[2]) : 20, solo = argc > 4 ? atoi(argv[4]) : -1;
    long clip = 0;
    m.volume = 8;
    if (sfx) seconds = SFX_COUNT * 3 / 2;
    else nh_music_play(&m, argc > 1 ? atoi(argv[1]) : 0);
    m.tempo = (uint8_t)(argc > 3 ? atoi(argv[3]) : 0);
    int tempo = m.tempo;
    for (int t = 0; t < seconds * 30; ++t) {
        if (sfx && t % 45 == 0) nh_sfx(&m, t / 45, 0);
        nh_music_tick(&m);
        m.tempo = (uint8_t)tempo;
        for (int i = 0; i < RATE / 30; ++i) {
            int32_t sum = 0;
            for (int c = 0; c < 8; ++c) {
                if (!V[c].on) continue;
                int32_t s = next(&V[c]);
                s = (s * V[c].vol) >> 8;
                if (solo < 0 || solo == c) sum += (s * MASTER) >> 9;
            }
            if (sum > 32767 || sum < -32768) ++clip;
            int16_t o = (int16_t)(sum > 32767 ? 32767 : (sum < -32768 ? -32768 : sum));
            fwrite(&o, 2, 1, stdout);
        }
    }
    fprintf(stderr, "%ld %ld\n", clip, starts);
    return 0;
}
