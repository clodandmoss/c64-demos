// ref.c : the same automaton as snow.asm, in C. The truth for t_snow.py and the
// engine of flakes.py. Built by hand as a shared library (build/ref.so).
/* Snow crystal in 8 bits, in place, exactly as snow.asm does it. Row r, column x = q - r, 1.0 = 256 */
#include <string.h>
typedef unsigned char u8;
#define R 47
#define AT(r,x) (((r) << 6) + 4 + (x))
u8 U[26 * 64], T[26 * 64], SL[26 * 64], SH[26 * 64], ORD[1024][2];  /* U vapour, T state, SL/SH collected water, ORD = order of freezing */
int W, tip, nfrozen, beta;
static int d6(int v, int o) { return (v + o) / 6; }  /* rounded division by 6, offset 0, 2 or 4 */
void border(int b) { beta = b; for (int r = 0; W + 1 - 2 * r >= 0; r++) U[AT(r, W + 1 - 2 * r)] = b; }  /* new ring at the edge gets vapour b */
// wake: mirror the neighbour back into the wedge, make it a boundary cell
static void wake(int q, int r) {
    if (r < 0) { q += r; r = -r; }
    if (q < r) { int t = q; q = r; r = t; }
    int i = AT(r, q - r);
    if (q + r > W || T[i]) return;
    T[i] = 1; SH[i] = U[i]; SL[i] = 0; U[i] = 0;
}
// freeze cell (row r, column x)
void freeze(int r, int x) {
    int i = AT(r, x), q = r + x; T[i] = 2; U[i] = 0; ORD[nfrozen][0] = q; ORD[nfrozen++][1] = r;
    if (q + r > tip) tip = q + r;
    wake(q + 1, r); wake(q - 1, r); wake(q, r + 1); wake(q, r - 1); wake(q + 1, r - 1); wake(q - 1, r + 1);
}
void start(int b, int margin) {
    memset(T, 0, sizeof T); memset(SL, 0, sizeof SL); memset(SH, 0, sizeof SH); memset(U, b, sizeof U);
    W = margin; tip = nfrozen = 0; freeze(0, 0); border(b);
}
/* returns number of cells frozen in all */
// one step; b = beta, g = gamma. c plays the role of the 6502 carry.
int step(int b, int g, int margin) {
    if (b != beta) border(b);
    while (W < R && W < tip + margin) { W++; border(b); }
    for (int r = 0; W - 2 * r >= 0; r++) {
        if (r) { U[AT(r, -1)] = U[AT(r - 1, 1)]; U[AT(r + 1, -2)] = U[AT(r - 1, 2)]; }  /* ghost cells across the diagonal */
        U[AT(r + 1, -1)] = U[AT(r, 1)];
        int c = 0;
        for (int x = W - 2 * r; x >= 0; x--) {
            int i = AT(r, x), dn = AT(r + 1, x), up = r ? AT(r - 1, x) : AT(1, x - 3);  /* up = row below in index terms; row 0 mirrors onto row 1 */
            if (T[i] == 2) continue;
            int s = U[i + 1] + U[i - 1] + c, p = s >> 1; c = s & 1;
            s = U[dn - 1] + U[dn - 2] + c; int q = s >> 1; c = s & 1;
            s = U[up + 1] + U[up + 2] + c; int v = s >> 1; c = s & 1;
            if (!T[i]) { U[i] = (U[i] >> 1) + (U[i] & 1) + d6(v, 4) + d6(p, 0) + d6(q, 2); c = 0; continue; }  /* dry cell */
            int t = v + p + c; if (t > 255) t = 255; else { t += q; if (t > 255) t = 255; }  /* boundary cell: t = half the neighbour sum, clipped */
            int f = (SH[i] << 8 | SL[i]) + (t * 256 + 3) / 6 + g; SH[i] = f >> 8; SL[i] = f; c = 0;  /* 16 bit water: t*256/6 + gamma */
            if (f > 65535) freeze(r, x);
        }
    }
    return nfrozen;
}
