// ============================================================================
// practise.c : first stage of learning. A rough SID model in C searches, for
// every 1/50 s of a teacher sound, the 18 register bytes that sound most alike
// (by the band loudness measure "ear"). Search: population of 48, crossover
// and mutation, starting from the previous picture's answer.
// Usage: practise name tries seed -> build/name-seed.reg
// Build by hand, e.g. gcc -O3 -lm.
// ============================================================================
/* Practice in the head: a small SID model tries registers for each picture (1/50 s) until it sounds like the teacher. practise name tries seed -> build/name-seed.reg (18 bytes a picture) */
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <math.h>
#include <stdint.h>
typedef float F; enum { OS = 4, SR = 48000 * OS, NB = 56 }; static double FS = 48000. * 19656 / 985248;  /* 4x oversampling, 56 bands, real PAL frame rate */
typedef struct { uint16_t f; uint8_t pw, w, s; } V; typedef struct { V v[3]; uint8_t fc, rs, rt, md; } R;     /* w: control register without gate */  /* V voice, R = one register picture, S = chip state */
typedef struct { uint32_t ph[3], lf[3]; F env[3]; int st[3]; F lo, bp, d1, d2; F old[2048]; } S;
static uint64_t rs = 88172645463325252ull; static uint32_t rnd(void) { rs ^= rs << 13; rs ^= rs >> 7; rs ^= rs << 17; return rs >> 24; } static F rf(void) { return (rnd() & 0xffffff) / 16777216.f; } static F gs(void) { return (rf() + rf() + rf() + rf() - 2) * 1.7f; }  /* xorshift random; rf 0..1, gs about normal */
// play: run the chip model for one frame with registers r
/* one picture: n samples at 48000 */
static void play(S *s, const R *r, F *out, int n) {
// cutoff Hz about 46*fc+30, q from resonance
    double cy = 985248. / SR; F w0 = 2 * sinf(M_PI * fminf(46.f * r->fc + 30, 12000) / SR), q = 1.4f - r->rs / 15.f * 1.1f;
    for (int k = 0; k < 3; k++) { F lv = r->v[k].s * 17; if (lv > s->env[k] + 1) s->st[k] = 1; else if (!s->st[k]) s->st[k] = 2; }  /* louder sustain = retrigger, as the player does */
    for (int i = 0; i < n; i++) { F acc = 0; for (int o = 0; o < OS; o++) { F in = 0, dir = 0; uint32_t pp[3]; for (int k = 0; k < 3; k++) pp[k] = s->ph[k];
// oscillators (24 bit accumulators), then sync, waveforms, envelope
        for (int k = 0; k < 3; k++) { const V *v = &r->v[k]; uint32_t st = v->f * cy, p = (s->ph[k] + st) & 0xffffff; s->ph[k] = p; }
        for (int k = 0; k < 3; k++) { const V *v = &r->v[k]; int m = (k + 2) % 3; if (v->w & 2 && (s->ph[m] ^ pp[m]) & 0x800000 && s->ph[m] & 0x800000) s->ph[k] = 0; uint32_t p = s->ph[k]; F x = 0;
            if (v->w & 0x80) { uint32_t a = pp[k] >> 19, b = p >> 19; int c = (b - a) & 31; for (int j = 0; j < (c + 1) / 2 && j < 8; j++) { uint32_t l = s->lf[k]; s->lf[k] = (l << 1 | ((l >> 22 ^ l >> 17) & 1)) & 0x7fffff; } uint32_t l = s->lf[k]; x = ((l >> 20 & 1) << 7 | (l >> 18 & 1) << 6 | (l >> 14 & 1) << 5 | (l >> 11 & 1) << 4 | (l >> 9 & 1) << 3 | (l >> 5 & 1) << 2 | (l >> 2 & 1) << 1 | (l & 1)) / 127.5f - 1; }  /* noise: 23 bit LFSR clocked from phase bit 19 */
            else if (v->w & 0x40) x = (p >> 16) >= v->pw ? 1 : -1; else if (v->w & 0x20) x = p / 8388608.f - 1; else if (v->w & 0x10) { uint32_t t = v->w & 4 ? p ^ (s->ph[m] & 0x800000) : p; t = t & 0x800000 ? ~t & 0x7fffff : t & 0x7fffff; x = t / 4194304.f - 1; }  /* pulse, saw, triangle (w&4: ring modulation with the previous voice) */
// envelope: attack 2 ms steps, decay with the SID's exponential divisors
            F e = s->env[k], sl = v->s * 17; F stp = cy / 9; if (s->st[k] == 1) { e += stp; if (e >= 255) e = 255, s->st[k] = 2; } else if (e > sl) { e -= stp / (e > 93 ? 1 : e > 54 ? 2 : e > 26 ? 4 : e > 14 ? 8 : e > 6 ? 16 : 30); if (e < sl) e = sl; } s->env[k] = e; x *= e / 255; if (r->rt >> k & 1) in += x; else dir += x; }
// state variable filter: low, band, high as selected
        F hp = in - s->lo - q * s->bp; s->bp += w0 * hp; s->lo += w0 * s->bp; if (r->md & 1) dir += s->lo; if (r->md & 2) dir += s->bp; if (r->md & 4) dir += hp;
        s->d1 += .55f * (dir - s->d1); acc += s->d1; } out[i] = acc / OS; }
}
// ear: windows, FFT, mel like bands (mirrors ear.py)
/* loudness in 56 bands, a long and a short look */
static F win[2][2048], cs[1024], sn[1024]; static int br[2048], b0[2049]; static F bw[2049];
static void fft(F *re, F *im) { enum { N = 2048 }; for (int i = 0; i < N; i++) if (br[i] > i) { F t = re[i]; re[i] = re[br[i]]; re[br[i]] = t; t = im[i]; im[i] = im[br[i]]; im[br[i]] = t; } for (int h = 1; h < N; h *= 2) for (int k = 0; k < h; k++) { F c = cs[k * (N / 2 / h)], s = sn[k * (N / 2 / h)]; for (int i = k; i < N; i += 2 * h) { F a = re[i + h] * c - im[i + h] * s, b = re[i + h] * s + im[i + h] * c; re[i + h] = re[i] - a; im[i + h] = im[i] - b; re[i] += a; im[i] += b; } } }
// two windows in one complex FFT: real part long, imaginary part short
static void ear(const F *x, F *o) {   /* x: the last 2048 samples */
    F re[2048], im[2048]; for (int i = 0; i < 2048; i++) re[i] = x[i] * win[0][i], im[i] = x[i] * win[1][i]; fft(re, im); memset(o, 0, 2 * NB * sizeof(F));
    for (int k = 3; k < 700; k++) { int j = 2048 - k; F ar = (re[k] + re[j]) / 2, ai = (im[k] - im[j]) / 2, br_ = (im[k] + im[j]) / 2, bi = (re[j] - re[k]) / 2; F pa = ar * ar + ai * ai, pb = br_ * br_ + bi * bi; int b = b0[k]; F w = bw[k]; o[b] += pa * (1 - w); o[NB + b] += pb * (1 - w); if (b + 1 < NB) o[b + 1] += pa * w, o[NB + b + 1] += pb * w; }
    for (int i = 0; i < 2 * NB; i++) o[i] = powf(o[i] * 1e-3f, .23f);
}
static F far(const F *a, const F *b) { F e = 0; for (int i = 0; i < NB; i++) { F d = a[i] - b[i], c = a[NB + i] - b[NB + i]; e += d * d + .7f * c * c; } return e; }  /* squared distance, short window 0.7 */
static uint16_t hz(F f) { f = f * 16777216 / 985248; return f > 65535 ? 65535 : f < 20 ? 20 : f; }  /* Hz -> SID frequency value */
static const uint8_t WV[] = {0x10, 0x20, 0x40, 0x80, 0x14, 0x22, 0x40, 0x10, 0x40, 0x12, 0x42};  /* waveforms to try */
static F pk[12]; static int np;
// newv: random voice; 3 of 4 times its pitch is a peak of the teacher
static void newv(V *v) { v->f = np && rf() < .75f ? hz(pk[rnd() % np] / (rnd() % 3 ? 1 : 1 + rnd() % 4) * (1 + gs() * .01f)) : hz(60 * powf(2, rf() * 7.3f)); v->pw = rnd() & 1 ? 128 : 4 + rnd() % 248; v->w = WV[rnd() % sizeof WV]; if (v->w == 0x80) v->f = 500 + rnd() % 65000; v->s = rnd() % 16; }
// mut: 1-3 random changes; case 13 copies the voice of the last picture
static void mut(R *r, const R *bfr) { int n = 1 + rnd() % 3; while (n--) { V *v = &r->v[rnd() % 3]; switch (rnd() % 14) {
    case 0: newv(v); break; case 1: case 2: { int f = v->f * (1 + gs() * .02f); v->f = f > 65535 ? 65535 : f; } break; case 3: { int f = v->f * (1 + gs() * .003f) + rnd() % 5 - 2; v->f = f > 65535 ? 65535 : f < 0 ? 0 : f; } break; case 4: { F m[] = {.5f, 2, 1.5f, .6667f, 3, .3333f}; int f = v->f * m[rnd() % 6]; if (f < 65536) v->f = f; } break;
    case 5: v->pw += gs() * 20; break; case 6: v->w = WV[rnd() % sizeof WV]; break; case 7: case 8: { int s = v->s + (rnd() & 1 ? 1 : -1) * (1 + rnd() % 3); v->s = s < 0 ? 0 : s > 15 ? 15 : s; } break; case 9: v->s = 0; break;
    case 10: { int f = r->fc + gs() * 25; r->fc = f < 0 ? 0 : f > 255 ? 255 : f; } break; case 11: r->rt = rnd() & 7; r->md = rnd() & 7; break; case 12: r->rs = rnd() & 15; break; case 13: *v = bfr->v[v - r->v]; break; } } }
// main: load teacher, build windows and tables, then picture by picture
int main(int n, char **a) {
    char fn[99]; static F t[48000 * 3]; sprintf(fn, "build/%s.f32", a[1]); FILE *f = fopen(fn, "rb"); static F raw[48000 * 3 + 2048]; int len = fread(raw + 2048, 4, 48000 * 3, f); fclose(f); (void)t; int tries = atoi(a[2]), T = (len - 4096) / FS + .5; for (const char *c = a[1]; *c; c++) rs = rs * 31 + *c; const char *sd = n > 3 ? a[3] : "1"; rs += atoi(sd) * 7777777ull;
    for (int i = 0; i < 2048; i++) { win[0][i] = i >= 128 ? .5f - .5f * cosf(2 * M_PI * (i - 128) / 1920) : 0; win[1][i] = i >= 1088 ? 1.4f * (.5f - .5f * cosf(2 * M_PI * (i - 1088) / 960)) : 0; int r = 0; for (int b = 0; b < 11; b++) r |= (i >> b & 1) << (10 - b); br[i] = r; } for (int i = 0; i < 1024; i++) cs[i] = cosf(M_PI * i / 1024), sn[i] = -sinf(M_PI * i / 1024);
    for (int k = 3; k < 700; k++) { F h = k * 23.4375f, m = NB * logf(1 + h / 300) / logf(1 + 16500 / 300.f) - 4; m = m < 0 ? 0 : m > NB - 1.01f ? NB - 1.01f : m; b0[k] = m; bw[k] = m - b0[k]; }
    enum { P = 48 }; static R pop[P * 2]; static F sc[P * 2]; static S st, tr; memset(&st, 0, sizeof st); for (int k = 0; k < 3; k++) st.lf[k] = 0x7ffff8; R last; memset(&last, 0, sizeof last); static uint8_t reg[400][18]; double tot = 0, ref = 0; static F all[48000 * 3];
// want = heard teacher at the end of this picture
    for (int q = 0; q < T; q++) { int e0 = q * FS, e1 = (q + 1) * FS, m = e1 - e0; F want[2 * NB], got[2 * NB], zero[2 * NB] = {0}; ear(raw + e1, want); ref += far(want, zero);
// up to 10 spectral peaks, position refined by a parabola
        { F re[2048], im[2048] = {0}; for (int i = 0; i < 2048; i++) re[i] = raw[e1 + i] * win[0][i]; fft(re, im); np = 0; F mg[720]; for (int k = 0; k < 720; k++) mg[k] = re[k] * re[k] + im[k] * im[k]; for (int g = 0; g < 10; g++) { int b = 0; F bm = 1e-9; for (int k = 3; k < 700; k++) if (mg[k] > mg[k - 1] && mg[k] >= mg[k + 1]) { int no = 0; for (int j = 0; j < np; j++) no |= fabsf(pk[j] / 23.4375f - k) < 1.5f; if (!no && mg[k] > bm) bm = mg[k], b = k; } if (b) { F l = sqrtf(mg[b - 1]), c = sqrtf(mg[b]), r = sqrtf(mg[b + 1]); pk[np++] = (b + .5f * (l - r) / (l - 2 * c + r + 1e-9f)) * 23.4375f; } } }
// search: it 0 = hold the last picture, then variations, then evolution
        R best = last; F bs = 1e9; int have = 0; for (int it = 0; it < tries; it++) { R c; if (!it) c = last; else if (it < P * 4 || rnd() % 20 == 0) { c = last; for (int k = 0; k < 3; k++) if (rnd() & 1) newv(&c.v[k]); if (rnd() & 1) c.rt = 0; mut(&c, &last); } else { int x = rnd() % have, y = rnd() % have; c = pop[sc[x] < sc[y] ? x : y]; if (rnd() % 6 == 0) c.v[rnd() % 3] = pop[rnd() % have].v[rnd() % 3]; mut(&c, &last); }
            tr = st; F out[1100]; play(&tr, &c, out, m); static F w[2048]; memcpy(w, st.old + m, (2048 - m) * 4); memcpy(w + 2048 - m, out, m * 4); ear(w, got); F e = far(got, want); if (it) { e *= 1 + 1e-3f * (memcmp(&c, &last, sizeof c) != 0); }  /* evaluate on a copy of the chip state; small penalty for changing */
            if (have < P) { pop[have] = c; sc[have++] = e; } else { int x = rnd() % P; for (int k = 0; k < 3; k++) { int y = rnd() % P; if (sc[y] > sc[x]) x = y; } if (e < sc[x]) pop[x] = c, sc[x] = e; } if (e < bs) bs = e, best = c; }
        F out[1100]; play(&st, &best, out, m); memmove(st.old, st.old + m, (2048 - m) * 4); memcpy(st.old + 2048 - m, out, m * 4); memcpy(all + e0, out, m * 4); last = best; tot += bs;  /* commit the best: advance the real chip state */
        uint8_t *g = reg[q]; for (int k = 0; k < 3; k++) { g[k * 5] = best.v[k].f; g[k * 5 + 1] = best.v[k].f >> 8; g[k * 5 + 2] = best.v[k].pw; g[k * 5 + 3] = best.v[k].w; g[k * 5 + 4] = best.v[k].s << 4; } g[15] = best.fc; g[16] = best.rs << 4 | best.rt; g[17] = best.md << 4 | 15; }  /* pack into the 18 byte picture format */
    sprintf(fn, "build/%s-%s.reg", a[1], sd); f = fopen(fn, "wb"); fwrite(reg, 18, T, f); fclose(f); sprintf(fn, "build/%s-sim%s.f32", a[1], sd); f = fopen(fn, "wb"); fwrite(all, 4, (int)(T * FS), f); fclose(f); printf("%-7s %s %2d pictures, left over %.1f%% of silence\n", a[1], sd, T, 100 * tot / ref);  /* write registers and the model's sound; print what is left over */
}
