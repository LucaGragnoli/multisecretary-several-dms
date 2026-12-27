// Regret when all m decision makers use the same policy; abilities uniform on [0,1].
//
// usage: uniform tables.bin policy T runs seed
//   policy  0 non-adaptive, 2 Adaptive-Index, 3 with learned acceptance rate, 4 with visible budgets
//   tables  written by repro/policies_uniform.py: the bar for each hiring rate
// output, one line per run: regret per DM, unused positions per DM
#include <math.h>
#include <stdio.h>
#include <stdlib.h>
#include "rng.h"
#define G 4001
#define MAXM 16
static double bar_table[G], yield_table[G], joint_table[G];

// sum of the k largest of a[0..n-1]
static double topk(float *a, int n, int k) {
  double z = 0;
  if (k >= n) { for (int i = 0; i < n; i++) z += a[i]; return z; }
  int l = 0, r = n - 1;
  while (l < r) {
    float p = a[(l + r) / 2]; int i = l, j = r;
    while (i <= j) {
      while (a[i] > p) i++;
      while (a[j] < p) j--;
      if (i <= j) { float t = a[i]; a[i] = a[j]; a[j] = t; i++; j--; }
    }
    if (k - 1 <= j) r = j; else if (k - 1 >= i) l = i; else break;
  }
  for (int i = 0; i < k; i++) z += a[i];
  return z;
}
static double interp(const double *t, double max, double r) {
  double x = r / max * (G - 1); int i = (int)x;
  return t[i] + (x - i) * (t[i + 1] - t[i]);
}
// ability needed for an offer when she wants to hire r per candidate
static double bar_for(const double *t, double max, double r) {
  return r <= 0 ? 1e9 : r >= max ? -1e9 : interp(t, max, r);
}

int main(int argc, char **v) {
  if (argc != 6) return 1;
  double head[7];
  FILE *f = fopen(v[1], "rb");
  if (!f || fread(head, 8, 7, f) != 7 || fread(bar_table, 8, G, f) != G ||
      fread(yield_table, 8, G, f) != G || fread(joint_table, 8, G, f) != G) return 1;
  fclose(f);
  int m = (int)head[0];
  double alpha = head[1], b = head[2], long_run_bar = head[3], slope = head[4], max = head[5], joint_max = head[6];
  int policy = atoi(v[2]), T = atoi(v[3]), runs = atoi(v[4]); uint64_t seed = strtoull(v[5], 0, 10);
  int K = (int)llround(alpha * T);
  if (m > MAXM) return 1;
  float *avail = malloc(sizeof(float) * (size_t)T * m);
  if (!avail) return 1;
  int n[MAXM], left[MAXM];
  double got[MAXM], weight[MAXM], rate[MAXM], bar[MAXM], ability[MAXM], taste[MAXM];

  for (int r = 0; r < runs; r++) {
    seed_run(seed, r);
    for (int i = 0; i < m; i++) { n[i] = 0; left[i] = K; got[i] = 0; weight[i] = 20; rate[i] = 1; }
    for (int t = 0; t < T; t++) {
      int S = T - t; double mean = 0;
      for (int i = 0; i < m; i++) mean += left[i];
      mean /= (double)m * S;
      for (int i = 0; i < m; i++) {
        double rho = (double)left[i] / S;
        if (left[i] <= 0) bar[i] = 1e9;
        else if (policy == 0) bar[i] = long_run_bar;
        else if (policy == 2) bar[i] = bar_for(bar_table, max, rho);
        else if (policy == 3) bar[i] = bar_for(bar_table, max, rho / rate[i]);
        else {
          double x = bar_for(joint_table, joint_max, mean);
          bar[i] = (x < -1e8 || x > 1e8) ? x : x - (rho - mean) / (slope * (1 + b / (m - 1)));
        }
      }
      U();  // one unused draw, kept so that the published numbers are reproduced exactly
      double best = -1; int winner = -1;
      for (int i = 0; i < m; i++) {
        ability[i] = U(); taste[i] = U();
        if (ability[i] > bar[i] && taste[i] > best) { best = taste[i]; winner = i; }
      }
      for (int i = 0; i < m; i++) {
        if (taste[i] >= best || i == winner) avail[(size_t)i * T + n[i]++] = (float)ability[i];
        if (policy == 3 && left[i] > 0 && ability[i] > bar[i]) {
          // rate = learned acceptance rate relative to the long-run one, starting weight 20
          double want = (double)left[i] / S / rate[i];
          double expected = want >= max ? yield_table[G - 1] : interp(yield_table, max, want);
          weight[i] += expected;
          rate[i] += ((i == winner) - rate[i] * expected) / weight[i];
          if (rate[i] < .05) rate[i] = .05;
          if (rate[i] > 20) rate[i] = 20;
        }
      }
      if (winner >= 0) { left[winner]--; got[winner] += (float)ability[winner]; }
    }
    double loss = 0, unused = 0;
    for (int i = 0; i < m; i++) { loss += topk(avail + (size_t)i * T, n[i], K) - got[i]; unused += left[i]; }
    printf("%.6f %.3f\n", loss / m, unused / m);
  }
  free(avail);
  return 0;
}
