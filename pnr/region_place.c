/* Region-constrained placer for StrideSense.
 * Each cell stays inside its block's rectangle. Cells start spread evenly over the rows of
 * their region and simulated annealing swaps positions (or slides a cell along its row) to
 * minimise half-perimeter wire length. OpenROAD legalises the result afterwards.
 * usage: region_place cells.txt nets.txt out.txt                                        */
#include <stdio.h>
#include <stdlib.h>
#include <math.h>
#include <stdint.h>
#define MR 16
static uint64_t s = 88172645463325252ull;
static inline uint64_t rnd(void) { s ^= s << 13; s ^= s >> 7; s ^= s << 17; return s; }
static inline double uf(void) { return (rnd() >> 11) * (1.0 / 9007199254740992.0); }
int nc, nn, nr; char (*name)[96]; double *w, *x, *y; int *reg, *row;
double rx0[MR], ry0[MR], rx1[MR], ry1[MR]; int rows[MR], base[MR]; double load[4096];
int *cs, *cn, *ns, *np; double (*fx)[4];
static double hp(int n) {
  double a = fx[n][0], b = fx[n][1], c = fx[n][2], d = fx[n][3];
  for (int i = ns[n]; i < ns[n + 1]; i++) { int k = np[i];
    if (x[k] < a) a = x[k]; if (x[k] > b) b = x[k]; if (y[k] < c) c = y[k]; if (y[k] > d) d = y[k]; }
  return b > a ? b - a + d - c : 0; }
static int mark[1 << 16], stamp = 0;
static double local(int a, int b) { double t = 0; stamp++;
  for (int q = 0; q < 2; q++) { int c = q ? b : a; if (c < 0) continue;
    for (int i = cs[c]; i < cs[c + 1]; i++) { int n = cn[i]; if (mark[n] != stamp) { mark[n] = stamp; t += hp(n); } } }
  return t; }
/* density: bins one row high and 19 um wide; area above the target fill costs LAMBDA um per um^2 */
#define BX 32
#define BY 512
static double bin[MR][BY][BX], TGT = .56, LAMBDA = 4; double bw = 19.0, bh = 2.72;
static inline double *bp(int r, double X, double Y) { return &bin[r][(int)((Y - ry0[r]) / bh)][(int)((X - rx0[r]) / bw)]; }
static inline double over(double a) { double e = a - TGT * bw * bh; return e > 0 ? LAMBDA * e : 0; }
static double shift(double *p, double *q, double a) {            /* move area a from bin p to bin q */
  if (p == q) return 0; double o = over(*p) + over(*q); *p -= a; *q += a; return over(*p) + over(*q) - o; }
int main(int c, char **v) {
  FILE *f = fopen(v[1], "r"); if (fscanf(f, "%d %d", &nr, &nc) != 2) return 1;
  for (int i = 0; i < nr; i++) if (fscanf(f, "%lf %lf %lf %lf", rx0 + i, ry0 + i, rx1 + i, ry1 + i) != 4) return 1;
  name = malloc(nc * 96); w = malloc(nc * 8); x = malloc(nc * 8); y = malloc(nc * 8); reg = malloc(nc * 4); row = malloc(nc * 4);
  for (int i = 0; i < nc; i++) if (fscanf(f, "%95s %d %lf", name[i], reg + i, w + i) != 3) return 1;
  fclose(f); f = fopen(v[2], "r"); int tp; if (fscanf(f, "%d %d", &nn, &tp) != 2) return 1;
  ns = calloc(nn + 1, 4); np = malloc(tp * 4); fx = malloc(nn * 32); cs = calloc(nc + 2, 4); cn = malloc(tp * 4); int p = 0;
  for (int n = 0; n < nn; n++) { int k; if (fscanf(f, "%d %lf %lf %lf %lf", &k, fx[n], fx[n] + 1, fx[n] + 2, fx[n] + 3) != 5) return 1;
    ns[n] = p; for (; k--; p++) { if (fscanf(f, "%d", np + p) != 1) return 1; cs[np[p] + 1]++; } } ns[nn] = p; fclose(f);
  for (int i = 0; i < nc; i++) cs[i + 1] += cs[i];
  int *t = malloc((nc + 1) * 4); for (int i = 0; i < nc; i++) t[i] = cs[i];
  for (int n = 0; n < nn; n++) for (int i = ns[n]; i < ns[n + 1]; i++) cn[t[np[i]]++] = n;
  /* start: fill rows evenly, spreading the free space */
  int *mem[MR], cnt[MR] = {0}, b = 0;
  for (int r = 0; r < nr; r++) { mem[r] = malloc(nc * 4); rows[r] = (int)((ry1[r] - ry0[r]) / 2.72 + .01); base[r] = b; b += rows[r]; }
  for (int i = 0; i < nc; i++) mem[reg[i]][cnt[reg[i]]++] = i;
  for (int r = 0; r < nr; r++) { double tw = 0, W = rx1[r] - rx0[r]; int m = cnt[r];
    for (int i = m - 1; i > 0; i--) { int j = rnd() % (i + 1), q = mem[r][i]; mem[r][i] = mem[r][j]; mem[r][j] = q; }
    for (int i = 0; i < m; i++) tw += w[mem[r][i]];
    double st = W * rows[r] / tw, pos = 0; printf("region %d: %d cells, %d rows, utilisation %.1f%%\n", r, m, rows[r], 100 / st);
    for (int i = 0; i < m; i++) { int k = mem[r][i], R = (int)(pos / W); if (R >= rows[r]) R = rows[r] - 1;
      row[k] = R; x[k] = rx0[r] + fmin(fmax(pos - R * W + st * w[k] / 2, w[k] / 2), W - w[k] / 2); y[k] = ry0[r] + (R + .5) * 2.72; load[base[r] + R] += w[k]; pos += st * w[k]; } }
  for (int i = 0; i < nc; i++) *bp(reg[i], x[i], y[i]) += w[i] * 2.72;
  double H = 0; for (int n = 0; n < nn; n++) H += hp(n); printf("start wire length %.0f um\n", H);
  const long N = 160000000; double T0 = 60, T1 = .15;
  for (long it = 0; it < N; it++) { double fr = (double)it / N, T = T0 * pow(T1 / T0, fr);
    int a = rnd() % nc, r = reg[a]; double W = rx1[r] - rx0[r], span = fmax(6, (W + ry1[r] - ry0[r]) * (1 - fr) * .6);
    if (it & 1) { int q = mem[r][rnd() % cnt[r]]; if (q == a || fabs(x[a] - x[q]) + fabs(y[a] - y[q]) > span) continue;
      double lim = .70 * W, d = w[q] - w[a]; if (row[a] != row[q] && (load[base[r] + row[a]] + d > lim && d > 0)) continue;
      if (row[a] != row[q] && (load[base[r] + row[q]] - d > lim && d < 0)) continue;
      double o = local(a, q), X = x[a], Y = y[a]; x[a] = x[q]; y[a] = y[q]; x[q] = X; y[q] = Y;
      double *p1 = bp(r, X, Y), *p2 = bp(r, x[a], y[a]); double dl = local(a, q) - o + shift(p1, p2, (w[a] - w[q]) * 2.72);
      if (dl <= 0 || uf() < exp(-dl / T)) { H += dl; int R = row[a]; row[a] = row[q]; row[q] = R; load[base[r] + row[q]] += d; load[base[r] + row[a]] -= d; }
      else { shift(p2, p1, (w[a] - w[q]) * 2.72); x[q] = x[a]; y[q] = y[a]; x[a] = X; y[a] = Y; } }
    else { int R = row[a] + (int)((uf() - .5) * span / 2.72 * .6); if (R < 0 || R >= rows[r]) continue;   /* move to a new spot */
      if (R != row[a] && load[base[r] + R] + w[a] > .66 * W) continue;
      double X = x[a], Y = y[a], nx = X + (uf() - .5) * span; if (nx < rx0[r] + w[a] / 2 || nx > rx1[r] - w[a] / 2) continue;
      double o = local(a, -1); x[a] = nx; y[a] = ry0[r] + (R + .5) * 2.72; double *p1 = bp(r, X, Y), *p2 = bp(r, x[a], y[a]); double dl = local(a, -1) - o + shift(p1, p2, w[a] * 2.72);
      if (dl <= 0 || uf() < exp(-dl / T)) { H += dl; load[base[r] + row[a]] -= w[a]; load[base[r] + R] += w[a]; row[a] = R; } else { shift(p2, p1, w[a] * 2.72); x[a] = X; y[a] = Y; } } }
  H = 0; for (int n = 0; n < nn; n++) H += hp(n); printf("final wire length %.0f um\n", H);
  /* remove overlaps row by row, keeping order and staying as close as possible to the ideal x */
  double worst = 0;
  for (int r = 0; r < nr; r++) for (int R = 0; R < rows[r]; R++) { int *m = malloc((cnt[r] + 1) * 4), k = 0;
    for (int i = 0; i < cnt[r]; i++) if (row[mem[r][i]] == R) m[k++] = mem[r][i];
    for (int i = 1; i < k; i++) { int q = m[i], j = i; while (j && x[m[j - 1]] > x[q]) { m[j] = m[j - 1]; j--; } m[j] = q; }
    double *ox = malloc((k + 1) * 8); for (int i = 0; i < k; i++) ox[i] = x[m[i]];
    double (*cl)[3] = malloc((k + 1) * 24); int nl = 0, *first = malloc((k + 1) * 4);          /* Abacus clusters: e, q, width */
    #define GAP .92
    for (int i = 0; i < k; i++) { double ww = w[m[i]] + GAP; cl[nl][0] = 1; cl[nl][1] = ox[i] - ww / 2; cl[nl][2] = ww; first[nl++] = i;
      while (nl > 1) { double p1 = cl[nl - 2][1] / cl[nl - 2][0], p2 = cl[nl - 1][1] / cl[nl - 1][0];
        p1 = fmin(fmax(p1, rx0[r]), rx1[r] - cl[nl - 2][2]); p2 = fmin(fmax(p2, rx0[r]), rx1[r] - cl[nl - 1][2]);
        if (p1 + cl[nl - 2][2] <= p2) break;
        cl[nl - 2][1] += cl[nl - 1][1] - cl[nl - 1][0] * cl[nl - 2][2]; cl[nl - 2][0] += cl[nl - 1][0]; cl[nl - 2][2] += cl[nl - 1][2]; nl--; } }
    for (int l = 0; l < nl; l++) { double q = fmin(fmax(cl[l][1] / cl[l][0], rx0[r]), rx1[r] - cl[l][2]); int e = l + 1 < nl ? first[l + 1] : k;
      for (int i = first[l]; i < e; i++) { x[m[i]] = q + (w[m[i]] + GAP) / 2; q += w[m[i]] + GAP; worst = fmax(worst, fabs(x[m[i]] - ox[i])); } }
    free(m); free(ox); free(cl); free(first); }
  H = 0; for (int n = 0; n < nn; n++) H += hp(n); printf("after overlap removal %.0f um (largest shift %.1f um)\n", H, worst);
  f = fopen(v[3], "w"); for (int i = 0; i < nc; i++) fprintf(f, "%s %.3f %.3f\n", name[i], x[i] - w[i] / 2, y[i] - 1.36); fclose(f); return 0; }
