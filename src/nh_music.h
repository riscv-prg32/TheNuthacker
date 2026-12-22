/*
 * nh_music.h - the sequencer and the sound effects of The Nuthacker.
 *
 * The pattern/order design of the 8-bit trackers: a pattern is 16 steps, stored
 * as the mask of the steps where something happens and their values, and each
 * voice of an arrangement lists its patterns. A song is an arrangement with a
 * speed, a key, a lead instrument and some voices silent. Voice v plays on
 * synth channel v. Effects borrow channels 6 and 7 from the music, whose songs
 * keep their echo and second pad there.
 *
 * A song's speed is in half ticks per step, so tempos between two tick
 * counts are possible, and `tempo` shortens it (the Mouse King's fight). A drum
 * is two sounds a tick apart, a knock and its body, as on the SID.
 *
 * Per voice: a pulse-width sweep (the instrument cycles through `sweep`
 * neighbours, as the SID's PWM does), a stereo position and a ping-pong
 * swing that bounces each new note between the speakers, and an accent that
 * plays the notes off the beat more softly. A voice may be the echo of the lead,
 * some steps behind it, and then has no patterns of its own.
 *
 * No PRG32 call here: the includer defines NH_NOTE_ON and NH_NOTE_OFF.
 */
#ifndef NH_MUSIC_H
#define NH_MUSIC_H

#include <stdint.h>

#define NH_VOICES 8
#define NH_VOICE_HEADER 7
#define NH_SFX_CHANNELS 2

typedef struct {
    const uint8_t *s;
    uint8_t frames, ch;
    int8_t pan;
} nh_sfx_t;

typedef struct {
    uint16_t song_off;
    uint8_t song, playing, bars, voices, loop, fps, tempo;
    int8_t key, lead_key;
    uint8_t lead, mute, beat, pulse;                    /* pulse: steps since the last beat */
    uint8_t bar, step, finished;
    int8_t frames;          /* half ticks to the next step */
    uint8_t drum_ch, drum_inst, drum_note, drum_vol;    /* the body of the last drum */
    uint8_t count[NH_VOICES];
    int8_t swing[NH_VOICES];
    nh_sfx_t fx[NH_SFX_CHANNELS];
    uint8_t next_fx;
    uint8_t volume;     /* 0..8: 8 is full */
} nh_music_t;

/* What a voice does at a step of a pattern of its list: 0 (hold), or a value. */
static int nh_value(const uint8_t *order, int step) {
    /* a pattern number of ten bits and a signed transposition of six */
    const uint8_t *p = music_patterns + pattern_offsets[order[0] | ((order[1] & 0xc0) << 2)];
    unsigned mask = p[0] | (unsigned)p[1] << 8;
    if (!(mask >> step & 1u)) return MUSIC_HOLD;
    p += 2;
    for (mask &= (1u << step) - 1u; mask; mask &= mask - 1u) ++p;
    return *p < 12 ? *p : *p + ((order[1] & 63) ^ 32) - 32;
}

static int nh_fx_busy(const nh_music_t *m, int ch) {
    for (int i = 0; i < NH_SFX_CHANNELS; ++i)
        if (m->fx[i].s && m->fx[i].ch == ch) return 1;
    return 0;
}

static void nh_music_silence(nh_music_t *m) {
    for (int v = 0; v < NH_VOICES; ++v)
        if (!nh_fx_busy(m, v)) NH_NOTE_OFF(v);
}

static void nh_music_play(nh_music_t *m, int song) {
    if (m->playing && m->song == song) return;
    nh_music_silence(m);
    const uint8_t *s = songs[song];
    const uint8_t *d = song_data + (s[0] | s[1] << 8);
    m->song = (uint8_t)song;
    m->song_off = (uint16_t)(s[0] | s[1] << 8);
    m->fps = s[2];
    m->key = (int8_t)s[3];
    m->lead = s[4];
    m->lead_key = (int8_t)s[5];
    m->mute = s[6];
    m->beat = d[0];
    m->pulse = 0;
    m->bars = d[1];
    m->voices = d[2];
    m->loop = d[3];
    m->bar = 0;
    m->step = 0;
    m->frames = 0;
    m->drum_inst = 0;
    m->playing = 1;
    m->finished = 0;
    m->tempo = 0;
    for (int v = 0; v < NH_VOICES; ++v) {
        m->count[v] = 0;
        m->swing[v] = 1;
    }
}

static void nh_music_stop(nh_music_t *m) {
    nh_music_silence(m);
    m->playing = 0;
}

static uint8_t nh_scale(const nh_music_t *m, int vol) {
    return (uint8_t)(vol * m->volume / 8);
}

static void nh_music_step(nh_music_t *m) {
    const uint8_t *h = song_data + m->song_off + 4, *lead = h + NH_VOICE_HEADER, *next;
    for (int v = 0; v < m->voices; ++v, h = next) {
        int value;
        if (h[6]) {                                 /* the lead, h[6] steps ago */
            int at = m->bar * MUSIC_STEPS + m->step - h[6];
            next = h + NH_VOICE_HEADER;
            if (at < 0) at += m->bars * MUSIC_STEPS;
            value = nh_value(lead + at / MUSIC_STEPS * 2, at % MUSIC_STEPS);
        } else {
            next = h + NH_VOICE_HEADER + m->bars * 2;
            value = nh_value(h + NH_VOICE_HEADER + m->bar * 2, m->step);
        }
        if (m->mute >> v & 1) continue;
        if (nh_fx_busy(m, v)) continue;
        if (value == MUSIC_OFF) {
            NH_NOTE_OFF(v);
        } else if (value != MUSIC_HOLD) {
            int inst = v == 0 && m->lead != 255 ? m->lead : h[0], note = value, vol = h[1];
            int pan = (int8_t)h[2];
            if (value < 12) {                       /* drums */
                const uint8_t *kit = drum_kit + ((value - 2) & 3) * 4;
                inst = kit[0];
                note = kit[1];
                if (value == 4) { vol = vol * 2 / 3; pan = (m->count[v] & 1) ? 24 : -24; }
                m->drum_ch = (uint8_t)v;
                m->drum_inst = kit[2];
                m->drum_note = kit[3];
                m->drum_vol = nh_scale(m, vol);
            } else {
                note += m->key;
                if (v == 0 || h[6]) note += m->lead_key;
                if (m->pulse) vol -= vol * h[5] * (m->pulse * 2 == m->beat ? 1 : 2) / 32;
                if (h[4] > 1 && inst == h[0]) inst += m->count[v] % h[4];
                if (h[3]) {
                    m->swing[v] = (int8_t)-m->swing[v];
                    pan += m->swing[v] * (int)h[3];
                }
            }
            m->count[v]++;
            if (pan > 63) pan = 63;
            if (pan < -64) pan = -64;
            NH_NOTE_ON(v, inst, note, nh_scale(m, vol), pan);
        }
    }
    if (++m->pulse >= m->beat) m->pulse = 0;
    if (++m->step >= MUSIC_STEPS) {
        m->step = 0;
        if (++m->bar >= m->bars) {
            m->bar = 0;
            if (!m->loop) {
                nh_music_stop(m);
                m->finished = 1;
            }
        }
    }
}

/* Start an effect; pan follows where it happened on screen. */
static void nh_sfx(nh_music_t *m, int id, int pan) {
    int slot = m->next_fx;
    /* prefer a free channel */
    for (int i = 0; i < NH_SFX_CHANNELS; ++i)
        if (!m->fx[i].s) { slot = i; break; }
    m->next_fx = (uint8_t)((slot + 1) % NH_SFX_CHANNELS);
    m->fx[slot].s = sfx_data + sfx_offsets[id];
    m->fx[slot].frames = 1;
    m->fx[slot].ch = (uint8_t)(7 - slot);
    if (pan > 63) pan = 63;
    if (pan < -64) pan = -64;
    m->fx[slot].pan = (int8_t)pan;
}

/* Once per tick. */
static void nh_music_tick(nh_music_t *m) {
    if (m->playing) {
        if (m->drum_inst) {
            if (!nh_fx_busy(m, m->drum_ch)) NH_NOTE_ON(m->drum_ch, m->drum_inst, m->drum_note, m->drum_vol, 0);
            m->drum_inst = 0;
        }
        m->frames = (int8_t)(m->frames - 2);
        if (m->frames <= 0) {
            int fps = m->fps - m->tempo;
            m->frames = (int8_t)(m->frames + (fps < 3 ? 3 : fps));
            nh_music_step(m);
        }
    }
    for (int i = 0; i < NH_SFX_CHANNELS; ++i) {
        nh_sfx_t *f = &m->fx[i];
        if (!f->s || --f->frames) continue;
        if (f->s[0] == 255) {
            NH_NOTE_OFF(f->ch);
            f->s = 0;
            continue;
        }
        NH_NOTE_ON(f->ch, f->s[0], f->s[1], nh_scale(m, 235), f->pan);
        f->frames = f->s[2];
        f->s += 3;
    }
}

#endif
