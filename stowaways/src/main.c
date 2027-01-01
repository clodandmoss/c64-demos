/* STOWAWAYS: Clod and Moss on a Commodore 64. The rules of their world, their needs and choices. Values and lessons: net.s */
/* (cc65.) World, bodies, choosing, learning bookkeeping, speech and screen. It is the C64 copy of */
/* terrarium/world.py + life.py. All locals are 'static' on purpose: much faster code on a 6502. */
/* data.h comes from export.py (tables: rules, costs, colours, sentences, K_/V_/E_/T_ numbers). */
#include "build/data.h"
typedef unsigned char u8;
typedef unsigned int u16;
typedef signed char s8;
#define MAXT 100
#define FREE 255
#define WATER 255
/* screen $0400, colour RAM $d800, text font $2800, icon sprites from $2200 */
#define SCR ((u8 *)0x0400)
#define COL ((u8 *)0xd800)
#define FONT ((u8 *)0x2800)
#define SPRS ((u8 *)0x2200)
#define LOOKS 8         /* possibilities looked at for the value of what comes after */
#define DREAMS 16       /* ticks between two dreamed lessons: more often wears out the 24 memories (t_learn.py) */
extern u8 at[], dense[], pose[], face[], hvis[], fvis[], bg[], sbuf[], sgo[], spk[], spkn[], moving[], scol[], tgy[], tiles[];
extern u16 tgx[], bfsgoal, bfsfrom;
extern u8 *dirp, frames, sfx, rainv, key, hum;
#pragma zpsym("dirp")
extern u8 nv, nk, nh;
extern int qres, verr;
void net_base(void); void net_q(void); void net_learn(void);
/* assembly routines from sys.s (bfs, under) and net.s */
void __fastcall__ net_who(u8 w); u8 __fastcall__ rnd8(void); u8 bfs(void); u8 __fastcall__ under(const void *p);

/* at[]: the map. 0 = empty, i+1 = thing i (walkable), i+129 = thing i (blocks), 255 = water */
u8 at[840];
/* things (at most 100): kind, x, y, age, data. tk == 255 = free slot */
u8 tk[MAXT], tx[MAXT], ty[MAXT], ta[MAXT], td[MAXT];
/* memory of each mind: what kind thing i was and where it saw it last */
u8 mk[2][MAXT], mx[2][MAXT], my[2][MAXT];
u8 cx[2], cy[2], held[2], asleep[2], hot[2];
/* need[mind][0..4] = food, rest, warmth, company, wonder. 0 = fine, 65535 = desperate */
u16 need[2][5];
/* the current plan per mind: verb pv, kind pk, thing index pi, goal pgx/pgy, senses at decision time pd */
u8 plan[2], pv[2], pk[2], pi[2], pgx[2], pgy[2], pd[2][9], ph[2], way[2], pr[2];    /* plan: 0 none, 1 thinking, 2 going */
u16 pt[2], last[2], before[2];
u8 dir[840], path[2][64]; u16 lessons;
/* candidate options of the mind that is thinking now; 'think' = which mind, 255 = nobody */
u8 ov[120], ok[120], oi[120], on, oat, think = 255, bestv, bestk, besti;
int bests;
u8 nd[39], ni[39];
/* replay memory: 24 past moments per mind (9 senses, held, verb, kind) and their target values */
u8 ld[2][24][12]; int lt[2][24]; u8 ln[2], lp_[2];                       /* lessons to dream of */
/* c = the creature being handled, f = its friend */
u8 c, f, day, slot, slotn, light, phase, season, rain, cloud, cold, redraw = 255, snow, mode;
u16 tick, slept[2];
u8 *tc;
u8 lamp;
u8 bt[2], bl[2]; u16 bp[2];                                              /* word above a head */
u8 done, lx, lh;
u16 rowo[21];
s8 dl[4]; u8 ev;
u8 songt[2];

/* draw(p): one map cell to the screen. Screen code = character + ground type in bits 6-7 (ECM */
/* background: grass, sand, water, white). Trees paint a canopy into the cell above. */
/* ---------------------------------------------------------------- picture */
static u16 p_; static u8 a_, t_, g_;
void draw(u16 p) {
    p_ = p; if (p >= 840) return;
    a_ = at[p]; g_ = ground[p];
    if (a_ == WATER) t_ = (((u8)p * 7) ^ (u8)(p >> 3)) & 3 ? T_GRASS : T_WAVE;
    else if (a_) t_ = ktile[tk[(a_ & 127) - 1]];
    else {
        t_ = ((u8)p * 13 ^ (u8)(p >> 2)) & 15;
        t_ = g_ ? (t_ < 5 ? T_SAND : T_GRASS) : t_ == 3 ? T_TUFT : t_ == 9 ? T_TUFT2 : T_GRASS;
        if (p < 800) { a_ = at[p + 40]; if (a_ != WATER && a_ > 128 && tk[(a_ & 127) - 1] == K_TREE) t_ = T_CANOPY; }
    }
    SCR[p] = t_ | (u8)(g_ << 6); COL[p] = tc[t_];
}
u16 __fastcall__ pos(u8 x, u8 y) { return rowo[y] + x; }
static void put(u8 i) { static u16 p; p = pos(tx[i], ty[i]); at[p] = block[tk[i]] ? i + 129 : i + 1; draw(p); draw(p - 40); }
static void lift(u8 i) { static u16 p; p = pos(tx[i], ty[i]); at[p] = 0; draw(p); draw(p - 40); }
static u8 __fastcall__ rnd(u8 n) { return (u8)(((u16)rnd8() * n) >> 8); }

/* icon(s,t): make a sprite out of an 8x8 character (middle byte column of the top 8 lines) */
/* Sprite picture s = tile t */
static void icon(u8 s, u8 t) {
    static u8 *d, *q; static u8 i;
    d = SPRS + ((u16)(s + 18) << 6); q = tiles + ((u16)t << 3);
    for (i = 0; i < 63; ++i) d[i] = 0;
    for (i = 0; i < 8; ++i) d[i * 3 + 1] = q[i];
}
static void hold(u8 w, u8 k) { held[w] = k; if (k == K_NONE) { hvis[w] = 0; return; } icon(w, ktile[k]); hvis[w] = 0x80 | tcol[64 + ktile[k]]; }
static u8 feelt[2];
static void feel(u8 w, u8 t, u8 col) { icon(w + 2, t); fvis[w] = 0x80 | col; feelt[w] = 9; }

/* ---- text at the bottom: word wrap into 'line', scroll two rows up, print ---- */
/* ---------------------------------------------------------------- words on the last rows */
static u8 line[40], ll, wbuf[40], wl; static u8 ink;
static void flush(void) {
    static u8 i;
    for (i = 0; i < 80; ++i) { SCR[880 + i] = SCR[920 + i]; COL[880 + i] = COL[920 + i]; }
    for (i = 0; i < 40; ++i) { SCR[960 + i] = i < ll ? line[i] : 0; COL[960 + i] = ink; }
    ll = 0;
}
static void wordout(void) {
    static u8 i;
    if (ll + wl > 40) flush();
    for (i = 0; i < wl; ++i) line[ll++] = wbuf[i];
    wl = 0; if (ll < 40) line[ll++] = 0;
}
static void ch(u8 q) { if (q == ' ') wordout(); else if (wl < 39) wbuf[wl++] = q - 32; }
static void str(const char *s) { while (*s) ch(*s++); }
static void num(u16 n) { if (n > 9) num(n / 10); ch('0' + n % 10); }
/* word(w,k): the private word of mind w for kind k (9 bytes each). Invented on first use. */
static char *word(u8 w, u8 k) {
    static char *s; static u8 i, n;
    s = words + (u16)(w * 39 + k) * 9;
    if (!*s) {
        n = rnd(3) ? 2 : 3;
        for (i = 0; i < n; ++i) { s[i * 2] = (w ? "mnlsrwp" : "ptkmndb")[rnd(7)]; s[i * 2 + 1] = "aeiou"[rnd(5)]; }
        s[n * 2] = 0;
    }
    return s;
}
static const char *const NAME[39] = {"bush","berrybush","berry","tree","nut","kernel","stick","stone","flower","mushroom","shell","clay","water","fire","pot","jam","berry pot","water pot","fish","grilled fish","seed","sprout","melon plant","melon","bell","drum","mirror","ball","lamp","book","cube","frog","butterfly","drawing","friend","cave","sky","none","bottle"};
static void thing(u8 k) {
    if (k == K_NONE) str("nothing"); else if (k == K_SKY) str("the sky"); else if (k == K_FRIEND) str(f ? "Moss" : "Clod");
    else { str(word(c, k)); ch('('); str(NAME[k]); ch(')'); }
}
/* out(): print one sentence byte. >= 128 = compressed pair (recursive), 1..4 = placeholders */
static void out(u8 q) {
    if (q >= 128) { q = (q & 127) << 1; out(under(pairs + q)); out(under(pairs + 1 + q)); return; }
    if (q == 1) thing(lx); else if (q == 2) thing(lh); else if (q == 3) str(f ? "Moss" : "Clod"); else if (q == 4) num(day); else ch(q);
}
/* say(t): fetch sentence t from the RAM under I/O and print it */
static void say(u8 t) {
    static u8 *s, b;
    if (t == 255 || mode) return;
    s = sent + under(soff + t) + ((u16)under((u8 *)(soff + t) + 1) << 8); ink = c > 1 ? 7 : c ? 15 : 10; ll = wl = 0;
    if (c < 2) str(c ? "Moss: " : "Clod: ");
    while ((b = under(s)) != 0) { ++s; out(b); }
    wordout(); flush();
}
/* post(): say it, but not too often */
static void post(u8 t, u8 force) {
    if (t == 255 || (u16)(tick - last[c]) < (force ? 30 : 110)) return;
    last[c] = tick; say(t);
}

/* ---- adding, removing, moving things ---- */
/* ---------------------------------------------------------------- things */
static u8 add(u8 k, u8 x, u8 y, u8 by, u8 g) {
    static u8 i, n, a, b; static u16 p;
    for (i = 0; i < MAXT && tk[i] != FREE; ++i);
    if (i == MAXT) return 255;
    for (n = 0; n < 60; ++n) {
        if (n || !by) {
            if (by) { a = x + rnd(5 + (n >> 3)) - 2 - (n >> 4); b = y + rnd(5 + (n >> 3)) - 2 - (n >> 4); } else { a = rnd(MW); b = rnd(MH); }
        } else { a = x; b = y; }
        if (a >= MW || b >= MH) continue;
        p = pos(a, b);
        if (at[p] || !(g & (ground[p] + 1))) continue;
        if (block[k] && ((a == cx[0] && b == cy[0]) || (a == cx[1] && b == cy[1]))) continue;
        tk[i] = k; tx[i] = a; ty[i] = b; ta[i] = 0; td[i] = 0; put(i);
        return i;
    }
    return 255;
}
static void gone(u8 i) { lift(i); tk[i] = FREE; mk[0][i] = mk[1][i] = FREE; }
static void turn(u8 i, u8 k) { tk[i] = k; ta[i] = td[i] = 0; put(i); }
static void move(u8 i, u8 x, u8 y) {
    static u16 p;
    if (x >= MW || y >= MH) return;
    p = pos(x, y);
    if (at[p]) return;
    lift(i); tx[i] = x; ty[i] = y; put(i);
}
static u8 count(u8 k) { static u8 i, n; n = 0; for (i = 0; i < MAXT; ++i) if (tk[i] == k) ++n; return n; }

/* ---- needs ---- */
/* ---------------------------------------------------------------- feelings */
/* pain(): total discomfort from the five needs via the cost curves (4096 = 1.0) */
static u16 pain(u8 w) { static u16 s, *n; n = need[w]; s = cost_food[n[0] >> 9] + cost_rest[n[1] >> 9] + cost_warmth[n[2] >> 9] + cost_company[n[3] >> 9] + cost_wonder[n[4] >> 9]; return s; }
static void change(u8 w, u8 n, int d) {                                  /* d in 1/65536 */
    static u16 *q, v; q = &need[w][n]; v = *q + d;
    if (d < 0) { if (v > *q) v = 0; } else if (v < *q) v = 0xffff;
    *q = v;
}
/* body(): needs drift every tick: hunger grows, warmth depends on fire/cold, company on distance */
static void body(void) {
    static u8 i, k, close; static int d;
    if (!((u8)(tick + c) & 3)) {
        hot[c] = 0;
        for (i = 0; i < MAXT; ++i) { k = tk[i]; if ((k == K_FIRE || k == K_CAVE) && (u8)(tx[i] - cx[c] + 2) < 5 && (u8)(ty[i] - cy[c] + 2) < 5) { hot[c] = 1; break; } }
    }
    close = (u8)(cx[0] - cx[1] + 3) < 7 && (u8)(cy[0] - cy[1] + 3) < 7;
    change(c, 0, asleep[c] ? 15 : 34);
    change(c, 1, asleep[c] ? -101 : 34 - (light >> 4));
    d = hot[c] ? -728 : ((((int)cold - 110) * 7) >> 4);
    if (close && asleep[c]) d -= 44;
    change(c, 2, d);
    d = close ? -73 : sociable[c];
    change(c, 3, asleep[c] ? d >> 2 : d);
    if (!asleep[c]) change(c, 4, 172);
}
/* look(): sight radius 5..8 by daylight. Note what is there, forget what has gone. A new kind of thing */
/* is interesting (wonder goes down). */
static void look(void) {
    static u8 i, k, x, y, r, rr, *mm, *a, *b, *m;
    r = 5 + (light >= 96) + (light >= 160) + (light >= 240); rr = r + r + 1;
    x = cx[c] - r; y = cy[c] - r; mm = mk[c]; a = mx[c]; b = my[c]; m = met + (c ? 39 : 0);
    for (i = 0; i < MAXT; ++i) {
        k = tk[i];
        if (k != FREE && (u8)(tx[i] - x) < rr && (u8)(ty[i] - y) < rr) {
            mm[i] = k; a[i] = tx[i]; b[i] = ty[i];
            if (!m[k]) { m[k] = 1; change(c, 4, -7800); lx = k; post(t_see[c * N_see], 0); }
        } else if (mm[i] != FREE && (u8)(a[i] - x) < rr && (u8)(b[i] - y) < rr) mm[i] = FREE;
    }
}

/* ---------------------------------------------------------------- choosing */
/* senses(): fill the 9 sense inputs from the high bytes of the needs etc., then precompute net_base */
static void senses(void) {
    static u8 i, *q; q = (u8 *)need[c] + 1;
    for (i = 0; i < 5; ++i) { dense[i] = *q; q += 2; }
    dense[5] = 255 - light; dense[6] = rain; dense[7] = cold; dense[8] = (u8)(cx[0] - cx[1] + 4) < 9 && (u8)(cy[0] - cy[1] + 4) < 9 ? 255 : 0;
    nh = held[c]; net_who(c); net_base();
}
static void opt(u8 v, u8 k, u8 i) { ov[on] = v; ok[on] = k; oi[on] = i; ++on; }
/* options(): for the nearest known thing of each kind: eat, touch, watch, take/use; plus the */
/* things that need no object (follow, talk, sleep, wander, sing ...) */
static void options(void) {
    static u8 i, k, d, a, *mm, *q, *r, x, y;
    for (i = 0; i < 39; ++i) nd[i] = 255;
    mm = mk[c]; q = mx[c]; r = my[c]; x = cx[c]; y = cy[c];
    for (i = 0; i < MAXT; ++i) {
        k = mm[i]; if (k == FREE) continue;
        d = q[i] >= x ? q[i] - x : x - q[i]; a = r[i]; d += a >= y ? a - y : y - a;
        if (d < nd[k]) { nd[k] = d; ni[k] = i; }
    }
    a = wet[pos(x, y)]; if (a) { d = a >> 4; d = d > 8 ? d - 8 : 8 - d; a &= 15; nd[K_WATER] = d + (a > 8 ? a - 8 : 8 - a); ni[K_WATER] = 255; }
    on = 0; a = held[c] == K_NONE ? V_TAKE : V_USE;
    for (k = 0; k < 39; ++k) if (nd[k] != 255) { opt(V_EAT, k, ni[k]); opt(V_TOUCH, k, ni[k]); opt(V_WATCH, k, ni[k]); opt(a, k, ni[k]); if (on > 100) break; }
    d = cx[f] >= x ? cx[f] - x : x - cx[f]; nd[K_FRIEND] = d + (cy[f] >= y ? cy[f] - y : y - cy[f]); nd[K_SKY] = nd[K_NONE] = 0;
    opt(V_FOLLOW, K_FRIEND, 255); opt(V_TOUCH, K_FRIEND, 255);
    if (!asleep[f]) { opt(V_TALK, K_FRIEND, 255); if (held[c] != K_NONE) opt(V_GIVE, K_FRIEND, 255); }
    if (need[c][1] > 19660) opt(V_SLEEP, K_NONE, 255);
    opt(V_WANDER, K_NONE, 255); opt(V_WATCH, K_SKY, 255); opt(V_SING, K_NONE, 255);
    if (held[c] != K_NONE) { opt(V_DROP, K_NONE, 255); opt(V_EAT, K_NONE, 255); opt(V_USE, K_NONE, 255); }
}
/* tried(): the 1024 byte hash of (held, verb, kind): low 5 bits count, high 3 bits dullness */
static u8 *tried(u8 w, u8 h, u8 v, u8 k) { return (w ? tried1 : tried0) + ((mh[h] + mv[v] + mk_[k]) & 1023); }
static void begin(void) { options(); senses(); think = c; oat = 0; bests = -32000; plan[c] = 1; }
/* ponder(): score ONE option per call, so thinking is spread over many main loop rounds: */
/* net value + curiosity (rarely tried, when bored) - walking distance - dullness + random noise. */
/* The noise is Gumbel distributed: "take the best score" then behaves like softmax sampling. */
/* Look at one more possibility: value + curiosity - way - boredom + a little chance */
static void ponder(void) {
    static u8 v, k, t; static int s; static u16 u, h;
    h = need[c][4] >> 8;
    v = ov[oat]; k = ok[oat]; nv = v; nk = k; net_q(); s = qres;
    t = *tried(c, held[c], v, k);
    u = ((u16)curious[c] * (u8)((h >> 1) + 32)) >> 6;                    /* 256 = 1.0 */
    s += (int)((u16)((isq[t & 31] * (u >> 2)) >> 2));
    s -= 82 + (v == V_WANDER ? 40 : nd[k] * 25);
    s -= (t >> 5) * 175;
    s += gumbel[rnd8()];
    if (s > bests) { bests = s; bestv = v; bestk = k; besti = oi[oat]; }
    ++oat;
}
/* route(): run the path search and follow the direction map into a list of at most 63 steps */
static void route(void) {
    static u8 n, d, *q; static u16 p;
    dirp = dir; bfsgoal = pos(pgx[c], pgy[c]); p = bfsfrom = pos(cx[c], cy[c]);
    if (!(way[c] = bfs())) return;
    for (q = path[c], n = 0; n < 63; ++n) { d = dir[p]; q[n] = d; if (d == 1) --p; else if (d == 2) ++p; else if (d == 3) p -= 40; else if (d == 4) p += 40; else break; }
    q[n] = 0;
}
/* decided(): all options scored: make the best one the plan and remember how it felt before */
static void decided(void) {
    static u8 i, n, x, y;
/* SHOW = recording build: the choice is forced to singing or talking */
#ifdef SHOW
    bestv = rnd8() & 1 ? V_SING : V_TALK; bestk = bestv == V_SING ? K_NONE : K_FRIEND; besti = 255;
#endif
    think = 255; plan[c] = 2; pv[c] = bestv; pk[c] = bestk; pi[c] = besti; ph[c] = held[c]; pt[c] = tick; before[c] = pain(c); way[c] = 0; pr[c] = 1;
    for (i = 0; i < 9; ++i) pd[c][i] = dense[i];
    pgx[c] = cx[c]; pgy[c] = cy[c];
    if (bestk == K_FRIEND) { pr[c] = bestv == V_FOLLOW || bestv == V_TALK ? 2 : 1; pgx[c] = cx[f]; pgy[c] = cy[f]; }
    else if (bestk == K_WATER) { n = wet[pos(cx[c], cy[c])]; pgx[c] += (n >> 4) - 8; pgy[c] += (n & 15) - 8; }
    else if (bestv == V_WANDER) {
        pr[c] = 0;
        for (n = 0; n < 20; ++n) { x = cx[c] + rnd(21) - 10; y = cy[c] + rnd(15) - 7; if (x < MW && y < MH && at[pos(x, y)] < 128) { pgx[c] = x; pgy[c] = y; break; } }
    } else if (besti != 255) { pgx[c] = mx[c][besti]; pgy[c] = my[c][besti]; }
}

/* ---- temporal difference learning ---- */
/* ---------------------------------------------------------------- learning */
/* lesson(): forward pass, error = wanted - predicted, one gradient step */
static void lesson(u8 v, u8 k, int want) { nv = v; nk = k; net_q(); verr = want - qres; net_learn(); ++lessons; }
/* remember(): ring buffer of 24 moments for dreaming */
static void remember(int want) {
    static u8 *l, i, n;
    n = lp_[c]; l = ld[c][n]; for (i = 0; i < 9; ++i) l[i] = pd[c][i];
    l[9] = ph[c]; l[10] = pv[c]; l[11] = pk[c]; lt[c][n] = want;
    if (++n == 24) n = 0; lp_[c] = n; if (ln[c] < 24) ++ln[c];
}
/* dream(): replay one old moment (experience replay) */
static void dream(void) {
    static u8 *l, i, n;
    if (!ln[c]) return;
    n = rnd(ln[c]); l = ld[c][n]; for (i = 0; i < 9; ++i) dense[i] = l[i];
    nh = l[9]; net_who(c); net_base(); lesson(l[10], l[11], lt[c][n]);
}
/* finish(): the plan is done. Apply the effects, compute the reward = how much pain went away, */
/* minus time and effort, plus joy that wears off with repetition. Then add 7/8 of the best of 8 */
/* random next options (the discounted future) and train the net on that target. */
static void finish(void) {
    static u8 i, n, *t, tn, first; static int r, best; static u16 j;
    n = known[c * NE + ev]; first = !n; if (n < 255) ++known[c * NE + ev];
    t = tried(c, ph[c], pv[c], pk[c]); tn = *t & 31;
    j = (joy[ev] * less[n >> 2]) >> 8; if (ev != E_NOTHING) j += isq[tn] >> 2;
    if (ev != E_SLEPT) for (i = 0; i < 4; ++i) if (dl[i]) { if (dl[i] > 63) change(c, i, 32000); else if (dl[i] < -63) { change(c, i, -32256); change(c, i, (int)(dl[i] + 63) * 512); } else change(c, i, (int)dl[i] * 512); }
    if (j) change(c, 4, j > 127 ? -32512 : -(int)(j << 8));
    r = (int)(before[c] - pain(c)); if (r > 3000) r = 3000; if (r < -3000) r = -3000;
    r = r * 3 - 41 - (int)(((u16)(tick - pt[c]) * 5) >> 1);
    i = *t >> 5; if (dullev[ev]) { if (i < 7) ++i; } else if (i && rnd8() < 128) --i;
    if (tn < 31) ++tn; *t = tn | i << 5;
    if (!asleep[f] && (u8)(cx[0] - cx[1] + 6) < 13 && (u8)(cy[0] - cy[1] + 6) < 13 && rnd8() & 1) { t = tried(f, ph[c], pv[c], pk[c]); if ((*t & 31) < 31) ++*t; }    /* seen from near by */
    options(); senses(); best = -32000;
    for (i = 0; i < LOOKS; ++i) { n = rnd(on); nv = ov[n]; nk = ok[n]; net_q(); if (qres > best) best = qres; }
    if (best > 8000) best = 8000; if (best < -8000) best = -8000;
    r += best - (best >> 3); remember(r);
    for (i = 0; i < 9; ++i) dense[i] = pd[c][i];
    nh = ph[c]; net_base(); lesson(pv[c], pk[c], r);
    lx = pk[c]; lh = ph[c];
    i = c * NE + ev; n = 0;
    if (first) post(t_first[i], 1);
    else if (rnd8() < 80) post(t_again[i] != 255 && rnd8() < 150 ? t_again[i] : t_first[i], 0);
    plan[c] = 0;
}

/* ---- doing ---- */
/* ---------------------------------------------------------------- doing */
/* sing(): take one of the own songs, often mutate or cross it. A near friend who likes it keeps it. */
static void sing(void) {
    static u8 *s, *d, i, n;
    s = songs + (c ? 80 : 0); n = rnd(4); d = sbuf + (c ? 16 : 0);
    if (rnd8() < 110) {                                                  /* a new one, made of an old one */
        for (i = 0; i < 16; ++i) d[i] = s[(n << 4) + i];
        i = rnd(16); d[i] = d[i] ? (rnd8() & 1 ? 0 : 1 + (d[i] + rnd(3)) % 10) : 2 + rnd(7);
        if (rnd8() < 90) { n = rnd(4); s += n << 4; i = 8; for (; i < 16; ++i) d[i] = s[i]; s -= n << 4; }
        n = rnd8() < 40 ? 1 + rnd(3) : 4; for (i = 0; i < 16; ++i) s[(n << 4) + i] = d[i];
    } else for (i = 0; i < 16; ++i) d[i] = s[(n << 4) + i];
    sgo[c] = 16; songt[c] = 40; feel(c, T_NOTE, c ? 1 : 7);
    if (!asleep[f] && nd[K_FRIEND] < 12) {
        i = 90 + rnd(160); change(f, 3, -(int)i * 38); change(f, 4, -(int)i * 25); dl[3] = -13 - (i >> 4);
        if (i > 190) { s = songs + (f ? 144 : 64); for (n = 0; n < 16; ++n) s[n] = d[n]; if (rnd8() < 90) feel(f, T_HEART, 2); }
    }
}
/* bubble(): word above the head, black on the white ECM background */
static void bubble(char *s) {
    static u8 n, i; static u16 p;
    for (n = 0; s[n]; ++n) spk[(c ? 9 : 0) + n] = s[n];
    spkn[c] = n; i = cx[c]; i = i > n >> 1 ? i - (n >> 1) : 0; if (i + n > 40) i = 40 - n;
    p = pos(i, cy[c] > 1 ? cy[c] - 2 : 0); bp[c] = p; bl[c] = n; bt[c] = 14;
    for (i = 0; i < n; ++i) { SCR[p + i] = letters[s[i] - 'a'] | 0xc0; COL[p + i] = 0; }
}
static void unbubble(u8 w) { static u8 i; for (i = 0; i < bl[w]; ++i) draw(bp[w] + i); bl[w] = 0; }
static u8 same(char *a, char *b) { while (*a == *b) { if (!*a) return 1; ++a; ++b; } return 0; }
/* talk(): say the word for something known. Friend understands it (same word for that thing) or */
/* learns it. This is how the two vocabularies slowly agree. */
static void talk(void) {
    static u8 i, n, k, h, w; static char *s, *q;
    k = 255; w = need[f][0] > need[f][4] ? 1 : 0;
    for (n = 0; n < 60; ++n) {
        i = rnd(MAXT); h = mk[c][i]; if (h == FREE) continue;
        k = h; if (n > 40 || (w && (h == K_BERRYBUSH || h == K_KERNEL || h == K_MELONPLANT || h == K_BERRY)) || (!w && (u8)(mx[c][i] - cx[c] + 6) < 13)) break;
    }
    ev = E_TALKED; dl[3] = -13; if (k == 255) return;
    s = word(c, k); bubble(s); h = 255;
    for (n = 0; n < 39; ++n) { q = words + (u16)(f * 39 + n) * 9; if (*q && same(s, q)) h = n; }
    change(f, 3, -13107); face[c] = cx[f] < cx[c]; face[f] = !face[c];
    if (h == k) {
        dl[3] = -32; change(c, 4, -16000); feel(f, T_HEART, 2);
        if (rnd8() < 60) { lx = k; post(t_word[c * N_word + rnd(N_word)], 0); }
    } else {
        change(c, 4, -3000); feel(f, T_WHAT, 1);
        q = words + (u16)(f * 39 + k) * 9;
        if (!*q || rnd8() < 110) { for (n = 0; n < 9; ++n) q[n] = s[n]; if (h != 255) words[(u16)(f * 39 + h) * 9] = 0; }
        if (h != 255 && rnd8() < 100) { lx = k; post(t_miss[c * N_miss + rnd(N_miss)], 0); }
    }
    if (mk[f][i] == FREE) { mk[f][i] = k; mx[f][i] = mx[c][i]; my[f][i] = my[c][i]; }
}
/* act(): do the planned verb. Look up (verb, held, kind) in the rules, then the 'special' case */
static void act(void) {
    static u8 *r, v, k, i, n, kk, h, j; static u8 x, y;
    v = pv[c]; k = pk[c]; i = pi[c]; h = held[c]; x = cx[c]; y = cy[c];
    dl[0] = dl[1] = dl[2] = dl[3] = 0; ev = E_NOTHING;
    if (v == V_WANDER) { ev = E_WALKED; return; }
    if (v == V_FOLLOW) { ev = E_TOGETHER; dl[3] = -15; return; }
    if (v == V_TALK) { talk(); return; }
    if (v == V_SING) { nd[K_FRIEND] = (cx[f] > x ? cx[f] - x : x - cx[f]) + (cy[f] > y ? cy[f] - y : y - cy[f]); sing(); ev = songt[f] ? E_DUET : E_SANG; return; }
    kk = k; if (v == V_EAT && k == K_NONE) kk = h;
    r = rules;
    for (n = 0; n < NRULES; ++n, r += 11) if (r[0] == v && (r[1] == 255 || r[1] == h) && (r[2] == 255 || r[2] == kk)) break;
    ev = r[3]; for (n = 0; n < 4; ++n) dl[n] = r[6 + n];
    if (r[5] != 255) hold(c, r[5]);
    j = r[4];
    if (j != 255) { if (i == 255 || k == K_NONE) { if (j == 254) hold(c, K_NONE); } else if (j == 254) gone(i); else turn(i, j); }
    if (v == V_EAT) sfx = ev == E_YUCK || ev == E_TOO_HARD ? 1 : 8;
    switch (r[10]) {
    case 1: add(K_SEED, x, y, 1, 1); break;
    case 2: add(K_POT, x, y, 1, 3); break;
    case 3: change(f, 3, -19660); feel(c, T_HEART, 2); feel(f, T_HEART, 2); sfx = 10; break;
    case 4: sfx = 6; if (rnd8() < 80 && add(K_NUT, tx[i], ty[i], 1, 3) != 255) { ev = E_NUT_FELL; sfx = 1; } break;
    case 5: sfx = 7; for (n = 0; n < 6; ++n) move(i, tx[i] + rnd(7) - 3, ty[i] + rnd(5) - 2); break;
    case 6: hum = 1; break;
    case 7: sfx = 2; break;
    case 8: sfx = 7; for (n = 3; n; --n) { x = tx[i]; y = ty[i]; move(i, x + (x > cx[c] ? n : x < cx[c] ? -n : 0), y + (y > cy[c] ? n : y < cy[c] ? -n : 0)); if (tx[i] != x || ty[i] != y) break; } break;
    case 9: hum = 2; break;
    case 10: if (i != 255 && k < K_WATER + 27 && carry[k] && h == K_NONE) { hold(c, k); gone(i); ev = E_GOT_IT; sfx = 7; } break;
    case 11: add(h, x, y, 1, 3); hold(c, K_NONE); break;
    case 12: hold(c, K_NONE); sfx = 7;
        if ((h == K_BERRY || h == K_KERNEL || h == K_JAM || h == K_MELON || h == K_GRILLEDFISH) && need[f][0] > 16384) change(f, 0, -22937); else if (held[f] == K_NONE) hold(f, h); else add(h, cx[f], cy[f], 1, 3);
        change(f, 3, -16384); feel(f, T_HEART, 2);
        if (h == K_STICK || h == K_STONE || h == K_CLAY || h == K_MUSHROOM || h == K_SEED || h == K_POT) { ev = E_GIFT_IGNORED; dl[3] = -13; }
        break;
    case 13: sfx = 1; break;
    case 14: sfx = 5; td[i] = 90; if (rain > 100) { gone(i); ev = E_NOTHING; dl[2] = 0; } break;
    case 15: sfx = 5; td[i] = td[i] > 180 ? 240 : td[i] + 60; break;
    case 16: sfx = 3; if (rnd8() < 77 && add(K_FISH, x, y, 1, 3) != 255) ev = E_FISH_CAUGHT; break;
    case 17: nd[K_FRIEND] = 5; sing(); break;
    case 18: sfx = 3; if (k == K_SPROUT) td[i] = td[i] > 200 ? 255 : td[i] + 45; else if (k == K_BUSH) ta[i] = 255; break;
    case 19: sfx = 4; break;
    case 20: if (!ground[pos(x, y)] && add(K_SPROUT, x, y, 1, 1) != 255) { hold(c, K_NONE); ev = E_PLANTED; sfx = 6; } break;
    case 21: if (ground[pos(x, y)] == 1 && add(K_DRAWING, x, y, 1, 2) != 255) { ev = E_DREW; sfx = 6; } break;
    case 22: ev = rain > 25 ? E_RAIN_SONG : light < 51 && cloud < 153 ? E_STARS : light > 25 && light < 140 ? E_PRETTY : E_NOTHING; break;
    }
}
/* step(): walk one tile along the path, or act when close enough (pr = required distance) */
static void step(void) {
    static u8 a, b, d;
    a = pgx[c] - cx[c]; b = pgy[c] - cy[c]; d = pr[c];
    if (pk[c] == K_FRIEND) { a = cx[f] - cx[c]; b = cy[f] - cy[c]; if (!((u8)tick & 7)) way[c] = 0; pgx[c] = cx[f]; pgy[c] = cy[f]; }
    /* (u8)(a+d) > d+d is one unsigned compare for |a| > d */
    if ((u8)(a + d) > d + d || (u8)(b + d) > d + d) {
        if ((u16)(tick - pt[c]) > 90) { plan[c] = 0; return; }
        if (!way[c]) { route(); if (!way[c]) { if (pi[c] != 255) mk[c][pi[c]] = FREE; plan[c] = 0; pt[c] = tick; return; } }
        d = path[c][way[c] - 1]; a = cx[c]; b = cy[c];
        if (d == 1) { --a; face[c] = 1; } else if (d == 2) { ++a; face[c] = 0; } else if (d == 3) --b; else if (d == 4) ++b; else { way[c] = 0; return; }
        if (at[pos(a, b)] >= 128) { way[c] = 0; return; }
        if (a == cx[f] && b == cy[f]) { if (rnd8() < 60) plan[c] = 0; return; }
        cx[c] = a; cy[c] = b; moving[c] = 1; ++way[c]; tgx[c] = (u16)a << 3; tgy[c] = b << 3;
        return;
    }
    if (think != 255) return;                                            /* one mind at a time on this machine */
    if (a) face[c] = a > 127;
    if (pv[c] == V_SLEEP) { asleep[c] = 1; pose[c] = 1; slept[c] = tick; return; }
    a = pi[c]; if (a != 255 && (tk[a] != pk[c] || tx[a] != pgx[c] || ty[a] != pgy[c])) { mk[c][a] = FREE; plan[c] = 0; return; }
    act(); finish();
}
/* sleeping(): dream every DREAMS ticks, wake when rested or hungry */
static void sleeping(void) {
    if (think == 255 && !(tick & (DREAMS - 1))) dream();
    if (think != 255) return;
    if ((need[c][1] < 1300 && (light > 64 || need[c][0] > 49000U || (u16)(tick - slept[c]) > 1500)) || (need[c][0] > 63500U && need[c][1] < 39000U)) {
        asleep[c] = pose[c] = 0; ev = E_SLEPT; dl[0] = dl[1] = dl[2] = dl[3] = 0; finish();
    }
}

/* ---- nature ---- */
/* ---------------------------------------------------------------- nature */
/* colours(): new colour set for day/dusk/night (and snow); redraw = 0 starts a row by row repaint */
static void colours(void) { static u8 i, *s; tc = tcol + ((u16)(phase + (snow ? 3 : 0)) << 6); s = sky_ + (phase + (snow ? 3 : 0)) * 3; for (i = 0; i < 3; ++i) bg[i] = s[i]; bg[3] = 1; redraw = 0; }
/* grow(): per thing ageing: bushes get berries, fire burns down, sprouts grow, animals move */
static void grow(u8 i) {
    static u8 k, r, w; k = tk[i]; if (k == FREE) return;
    r = rnd8(); w = season != 3; if (ta[i] < 255) ++ta[i];
    if (k == K_BUSH) { if (ta[i] > 40 && r < (!w ? 3 : rain > 25 ? 14 : 6)) turn(i, K_BERRYBUSH); }
    else if (k == K_FIRE) { if (td[i] < 2) { gone(i); sfx = 5; } else td[i] -= rain > 76 ? 2 : 1; }
    else if (k == K_SPROUT) { if (r & 1 || rain > 25) ++td[i]; if (td[i] > 130 && w) turn(i, K_MELONPLANT); }
    else if (k == K_FROG || k == K_BUTTERFLY) { if (r < (k == K_FROG ? 38 : 128) && (light > 40 || r < 10)) move(i, tx[i] + rnd(3) - 1, ty[i] + rnd(3) - 1); }
    else if (ta[i] == 255 && (k == K_DRAWING || k == K_FISH || k == K_MUSHROOM || k == K_FLOWER || k == K_BERRY) && r < 5) gone(i);
}
/* kinds that are restocked, and the wanted numbers per season */
static const u8 wk[10] = {K_FLOWER, K_MUSHROOM, K_NUT, K_STICK, K_STONE, K_SHELL, K_CLAY, K_BUTTERFLY, K_FROG, K_SEED};
static const u8 wn[4][10] = {{10,2,4,7,7,4,4,3,2,1}, {8,2,4,7,7,4,4,3,2,1}, {4,5,8,7,7,4,4,0,2,1}, {1,0,5,7,7,4,4,0,0,1}};
static const char *const SEAS[4] = {"spring", "summer", "autumn", "winter"};
/* clock(): status line: day, time (48 half hours), season, weather */
static void clock(void) {
    static u8 i, h; static const char *s; static u8 *d;
    d = SCR + 840; h = slot >> 1;
    for (i = 0; i < 40; ++i) { d[i] = 0; COL[840 + i] = 11; }
    d[0] = 'd' - 32; d[1] = 'a' - 32; d[2] = 'y' - 32; i = 4; if (day > 99) d[i++] = 16 + day / 100; if (day > 9) d[i++] = 16 + day / 10 % 10; d[i++] = 16 + day % 10;
    ++i; d[i++] = 16 + h / 10; d[i++] = 16 + h % 10; d[i++] = ':' - 32; d[i++] = slot & 1 ? 19 : 16; d[i++] = 16;
    ++i; for (s = SEAS[season]; *s; ++s) d[i++] = *s - 32;
    if (rain > 25) { ++i; for (s = season == 3 ? "snow" : "rain"; *s; ++s) d[i++] = *s - 32; }
    for (i = 24, s = mode ? "lesson" : "1-9 gift F1 mind"; *s; ++s, ++i) d[i] = *s - 32;
}
/* hour(): every half hour: light, temperature, phase of the day */
static void hour(void) {
    static u8 p;
    light = light_[slot]; p = light > 170 ? 0 : light > 50 ? 1 : 2;
    cold = (season == 0 ? 77 : season == 1 ? 26 : season == 2 ? 102 : 180) + (u8)((255 - light) * 3 / 10 >> 0) + (rain > 25 ? 40 : 0); if (cold < 20) cold = 255;
    snow = season == 3; if (p != phase || redraw == 254) { phase = p; colours(); }
    clock();
}
/* nature(): one world tick. 75 ticks = half hour, 3600 = a day (8 frames per tick = about 10 minutes), */
/* 8 days = a season. Only every 20th thing is grown per tick to spread the work. */
static void nature(void) {
    static u8 i, k, n;
    ++tick;
    if (++slotn == 75) { slotn = 0; if (++slot == 48) { slot = 0; ++day; if (!(day & 7)) { season = (season + 1) & 3; redraw = 254; } } hour();
        if (slot == 41) { c = day & 1; f = !c; post(t_evening[c * N_evening + rnd(N_evening)], 1); } }
    if ((u8)tick % 60 == 0) {
        k = cloud + rnd(47) - 23 + (cloud < 90); if (cloud > 200 && k < 100) k = 255; if (cloud < 50 && k > 200) k = 0; cloud = k;
        if (cloud > 174) rain = rain > 215 ? 255 : rain + 38; else rain = rain < 31 ? 0 : rain - 31;
        rainv = rain >> 5;
    }
    if (phase == 2) { if (season < 3 && !(tick & 25)) sfx = 12; } else if (rain < 50 && season < 3 && rnd8() < 7) sfx = rnd8() & 1 ? 11 : 13;
    k = (u8)(tick % 20); for (i = k; i < MAXT; i += 20) grow(i);
    if (tick % 240 == 0) for (i = 0; i < 10; ++i) {
        k = wk[i]; n = count(k);
        if (n < wn[season][i] && rnd8() < 150) add(k, 0, 0, 0, k == K_SHELL || k == K_CLAY || k == K_FROG ? 2 : 1);
    }
}
/* the F1 view: need bars, current deed, '?' while still thinking */
/* Needs as bars, what they do and how sure they were */
static const char *const VERB[12] = {"eats", "touches", "takes", "uses", "gives", "drops", "watches", "sleeps", "wanders", "follows", "talks", "sings"};
static void bar(u8 *d, u16 v) { static u8 i, n; n = v >> 13; for (i = 0; i < 6; ++i) d[i] = i <= n && v > 2000 ? '=' - 32 : '.' - 32; }
static void minds(void) {
    static u8 w, i, j; static u16 n; static u8 *d; static const char *s;
    d = SCR + 875; n = lessons; for (i = 0; i < 5; ++i) { *d-- = n || !i ? 16 + n % 10 : 0; n /= 10; }
    d = SCR + 880; for (i = 0; i < 120; ++i) { d[i] = 0; COL[880 + i] = i < 40 ? 11 : i < 80 ? 10 : 15; }
    for (s = "hungry tired  cold  alone  bored", i = 0; *s; ++s, ++i) d[i] = *s - 32;
    for (w = 0; w < 2; ++w) {
        d += 40; for (i = 0, j = 0; i < 5; ++i, j += 6) { bar(d + j, need[w][i]); d[j + 5] = 0; }
        s = VERB[pv[w]]; if (asleep[w]) s = "dreams"; else if (plan[w] == 1) { s = VERB[bestv]; d[39] = '?' - 32; } else if (!plan[w]) s = "thinks";
        for (i = 31; *s && i < 40; ++s, ++i) d[i] = *s - 32;
    }
}
static const u8 gifts[9] = {K_BALL, K_BELL, K_MIRROR, K_LAMP, K_BOOK, K_CUBE, K_DRUM, K_MELON, K_FLOWER};
/* guest(): keys 1..9 drop a gift from the sky, F1 toggles the mind view */
static void guest(void) {
    static u8 k, i;
    k = key; key = 0; if (!k) return;
    if (k == 10) { mode ^= 1; clock(); for (i = 0; i < 120; ++i) SCR[880 + i] = 0; return; }
    c = rnd8() & 1; f = !c; i = add(gifts[k - 1], cx[c], cy[c], 1, 3);
    if (i != 255) { sfx = 9; feel(c, T_WHAT, 1); post(t_sky[c * N_sky + rnd(N_sky)], 1); }
}
/* main(): set up the map and both creatures, then loop: think a bit, repaint a row, and every */
/* 8 video frames run one world tick. */
void main(void) {
    static u8 i, fr, w; static u16 p; static u8 *s;
    for (i = 0, p = 0; i < 21; ++i, p += 40) rowo[i] = p;
    s = SCR; for (p = 0; p < 1000; ++p) s[p] = 0;
    for (p = 0; p < 840; ++p) at[p] = ground[p] == 2 ? WATER : 0;
    for (i = 0; i < MAXT; ++i) { tk[i] = mk[0][i] = mk[1][i] = FREE; }
    tc = tcol; season = 0; day = 1; slot = 14; cloud = 77; phase = 9; scol[0] = 8; scol[1] = 15;
    for (i = 0; i < NTH0; ++i) { tk[i] = thk[i]; tx[i] = thx[i]; ty[i] = thy[i]; p = pos(tx[i], ty[i]); at[p] = block[tk[i]] ? i + 129 : i + 1; }
    for (w = 0; w < 2; ++w) {
        cx[w] = startx[w]; cy[w] = starty[w]; tgx[w] = (u16)cx[w] << 3; tgy[w] = cy[w] << 3; hold(w, held0[w]); last[w] = 0;
        for (i = 0; i < 5; ++i) need[w][i] = (u16)need0[w * 5 + i] << 8;
    }
    add(K_BOTTLE, cx[0], cy[0], 1, 2);
    hour(); redraw = 0; for (i = 0; i < 21; ++i) for (p = rowo[i], w = 0; w < 40; ++w, ++p) draw(p); redraw = 255;
    c = 2; for (i = 0; i < N_title; ++i) say(t_title[i]); fr = frames;
    /* the loop: thinking runs whenever there is time, the world runs at a fixed pace */
    for (;;) {
        if (think != 255) { c = think; f = !c; if (oat < on) { ponder(); if (oat < on) ponder(); } else decided(); }
        if (redraw < 21) { for (p = rowo[redraw], i = 0; i < 40; ++i, ++p) draw(p); ++redraw; if (redraw == 21) redraw = 255; }
        if ((u8)(frames - fr) < 8) continue;
        fr += 8; if ((u8)(frames - fr) > 60) fr = frames;  /* catch up, but never more than 60 frames */
        nature();
        if (day == 1 && (tick == 60 || tick == 110)) { c = tick == 110; f = !c; say(t_arrive[c]); }
        for (w = 0; w < 2; ++w) {
            c = (tick & 1) ^ w; f = !c; moving[c] = 0;
            if (feelt[c] && !--feelt[c]) fvis[c] = 0;
            if (bt[c] && !--bt[c]) unbubble(c);
            if (songt[c]) --songt[c];
            body();
            if (asleep[c]) { sleeping(); continue; }
            if ((u8)tick % 3 == c) look();
            if (need[c][1] > 65400U && plan[c] != 1 && !(plan[c] == 2 && pv[c] == V_SLEEP) && think == 255) { senses(); bestv = V_SLEEP; bestk = K_NONE; besti = 255; decided(); }
            if (!plan[c]) { if (think == 255) begin(); } else if (plan[c] == 2) step();
        }
        if (mode && !((u8)tick & 3)) minds();
        guest();
    }
}
