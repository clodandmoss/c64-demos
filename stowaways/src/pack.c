/* Own LZ cruncher for unpack.asm. Optimal parsing: for every file position it keeps the cheapest way (in bits) */
/* to get there, separately for "ended with literals" (L) and "ended with a copy" (C), then walks back. */
/* Packer: flat memory image to a stream of literals, repeats of the last distance and copies. pack in out
   Bits are read from the top of a byte. Number = interlaced Elias gamma, 0 = one more bit follows.
   After a copy: 0 literals, 1 new distance. After literals: 0 last distance again, 1 new distance.
   Literals: number, bytes. Again: number. New: number (distance-1)/256+1 (256 = end), byte (distance-1) and 255, number length-1 */
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
typedef struct { int cost, from, off, kind; } S;
static unsigned char d[70000], o[80000]; static int n, on, bm, bp;
/* gl(v) = bits needed by the gamma code of v */
static int gl(int v) { int b = 1; while (v > 1) v >>= 1, b += 2; return b; }
/* bit() writes into the current bit byte; bit bytes and data bytes are interleaved in one stream */
static void bit(int b) { if (!bm) { bm = 128; bp = on++; o[bp] = 0; } if (b) o[bp] |= bm; bm >>= 1; }
/* gam() = write one interlaced Elias gamma number */
static void gam(int v) { int h = 1; while (h * 2 <= v) h *= 2; while (h > 1) { h >>= 1; bit(0); bit((v & h) != 0); } bit(1); }
int main(int c, char **a) {
    FILE *f = fopen(a[1], "rb"); n = fread(d, 1, sizeof d, f); fclose(f);
    S *L = calloc(n + 1, sizeof(S)), *C = calloc(n + 1, sizeof(S)); int *head = malloc(65536 * 4), *prev = malloc(n * 4 + 4);
    memset(head, -1, 65536 * 4); for (int i = 0; i <= n; i++) L[i].cost = C[i].cost = 1 << 29;
    C[0].cost = 0; C[0].off = 1;
    for (int i = 0; i < n; i++) {
        /* try literal runs of 1..600 bytes from here */
        if (C[i].cost < 1 << 29) for (int l = 1; l <= 600 && i + l <= n; l++) { int k = C[i].cost + 1 + gl(l) + 8 * l; if (k < L[i + l].cost) L[i + l] = (S){k, i, C[i].off, 0}; }
        /* try "same offset again" (only possible after literals) */
        int of = L[i].off; if (L[i].cost < 1 << 29 && of && of <= i) for (int l = 1; i + l <= n && d[i + l - 1] == d[i + l - 1 - of]; l++) { int k = L[i].cost + 1 + gl(l); if (k < C[i + l].cost) C[i + l] = (S){k, i, of, 1}; }
        int b = L[i].cost < C[i].cost ? L[i].cost : C[i].cost, src = L[i].cost < C[i].cost ? 2 : 3;
        if (i + 1 < n) {
            /* search earlier matches with a 2 byte hash chain, at most 3000 candidates */
            int h = d[i] | d[i + 1] << 8, best = 1, tries = 0;
            for (int p = head[h]; p >= 0 && tries < 3000; p = prev[p], tries++) {
                int off = i - p; if (off > 65000) break; if (best > 1 && i + best < n && d[p + best] != d[i + best]) continue;
                int l = 0; while (i + l < n && d[p + l] == d[i + l] && l < 20000) l++;
                int oc = 1 + gl((off - 1) / 256 + 1) + 8; for (int q = 2; q <= l; q++) { int k = b + oc + gl(q - 1); if (k < C[i + q].cost) C[i + q] = (S){k, i, off, src}; }
                if (l > best) best = l; if (l > 2000) break;
            }
            prev[i] = head[h]; head[h] = i;
        }
    }
    /* walk the cheapest chain back from the end, then emit it forward */
    static S path[70000]; static int at[70000]; int m = 0, i = n, inl = L[n].cost < C[n].cost;
    while (i > 0) { S s = inl ? L[i] : C[i]; path[m] = s; at[m++] = i; inl = s.kind == 1 || s.kind == 2; i = s.from; }
    int gap = 0;
    for (int j = m - 1; j >= 0; j--) {
        S s = path[j]; int l = at[j] - s.from;
        if (s.kind == 0) { if (s.from) bit(0); gam(l); memcpy(o + on, d + s.from, l); on += l; }
        else if (s.kind == 1) { bit(0); gam(l); }
        else { bit(1); gam((s.off - 1) / 256 + 1); o[on++] = (s.off - 1) & 255; gam(l - 1); }
        /* 'gap' = how close the write pointer comes to the unread packed data when unpacking in place */
        if (at[j] - on > gap) gap = at[j] - on;
    }
    bit(1); gam(256); f = fopen(a[2], "wb"); fwrite(o, 1, on, f); fclose(f);
    printf("packed %d to %d, end of the packed data at least %d behind the end of the image\n", n, on, gap - (n - on)); return 0; }
