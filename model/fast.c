/* Fast, bit-exact versions of gait.encode() and network.run_int() for long recordings. */
#include <stdint.h>
#include <stdlib.h>
void encode(const int64_t *x, long T, int thr, uint8_t *out) {
  int64_t ref[9] = {0};
  for (long t = 0; t < T; t++) for (int c = 0; c < 9; c++) {
    int64_t d = x[t * 9 + c] - ref[c], a = llabs(d) / thr; int n = a > 4 ? 4 : (int)a;
    out[t * 18 + 2 * c + (d < 0)] = n; ref[c] += (d < 0 ? -1 : 1) * (int64_t)n * thr; } }
static inline int32_t sat(int32_t v) { return v > 32767 ? 32767 : v < -32768 ? -32768 : v; }
void run(const uint8_t *ev, long T, const int64_t *w, const int64_t *wo, const int64_t *th, const int64_t *b, const int64_t *c, const int64_t *s,
         int drop, int8_t *cls, uint8_t *ns, int32_t *V, uint8_t *tr) {
  int32_t re[64] = {0}, im[64] = {0}, W[18][64], C[64], S[64], H[64]; int32_t v[3] = {0};
  for (int n = 0; n < 64; n++) { C[n] = c[n]; S[n] = s[n]; H[n] = th[n] * 32; for (int i = 0; i < 18; i++) W[i][n] = w[i * 64 + n] * 32; }
  for (long t = 0; t < T; t++) {
    int32_t I[64] = {0}; const uint8_t *e = ev + t * 18;
    for (int i = 0; i < 18; i++) if (e[i]) for (int n = 0; n < 64; n++) I[n] += e[i] * W[i][n];
    int k = 0;
    for (int n = 0; n < 64; n++) { int32_t a = ((C[n] * re[n] - S[n] * im[n]) >> 10) + I[n], q = (S[n] * re[n] + C[n] * im[n]) >> 10;
      re[n] = sat(a) >> drop << drop; im[n] = sat(q) >> drop << drop; }
    for (int n = 0; n < 64; n++) { int z = re[n] > H[n]; if (z) { k++; for (int j = 0; j < 3; j++) v[j] += wo[n * 3 + j]; } if (tr) tr[t * 64 + n] = z; }
    int32_t o0 = v[0] + b[0], o1 = v[1] + b[1], o2 = v[2] + b[2];
    cls[t] = (o2 > o0 && o2 > o1) ? 2 : (o1 > o0); ns[t] = k;
    for (int j = 0; j < 3; j++) { v[j] -= v[j] >> 5; V[t * 3 + j] = v[j]; } } }
