// Two decision makers with different budgets, both using Adaptive-Index, abilities uniform on [0,1].
//
// usage: asymmetric P1 P2 T runs seed
//          P1, P2 are the long-run offer probabilities, so the budgets are P1 (1 - P2/2) and P2 (1 - P1/2) per candidate.
//          output, one line per run: for each decision maker, regret measured directly and regret from the formula
//          in the proof (less noisy)
//
// In the proof: regret = cost of wrong offers + cost of unused positions - benchmark term  (on average)
#include <math.h>
#include <stdio.h>
#include <stdlib.h>
#include "rng.h"

static double min1(double x) { return x < 1 ? x : 1; }

// sum of the k largest of a[0..n-1]
static double topk(float *a, int n, int k) {
  double z = 0;
  if (k < n) {
    int l = 0, r = n - 1;
    while (l < r) {
      float p = a[l + (r - l) / 2]; int i = l, j = r;
      while (i <= j) {
        while (a[i] > p) i++;
        while (a[j] < p) j--;
        if (i <= j) { float t = a[i]; a[i] = a[j]; a[j] = t; i++; j--; }
      }
      if (k - 1 <= j) r = j; else if (k - 1 >= i) l = i; else break;
    }
  } else k = n;
  for (int i = 0; i < k; i++) z += a[i];
  return z;
}

int main(int c, char **a) {
  if (c != 6) return 1;
  double P[2] = {atof(a[1]), atof(a[2])}, q[2] = {1 - P[1] / 2, 1 - P[0] / 2};
  int T = atoi(a[3]), runs = atoi(a[4]);
  uint64_t seed = strtoull(a[5], 0, 10);
  int K[2] = {(int)llround(P[0] * q[0] * T), (int)llround(P[1] * q[1] * T)};
  float *avail[2] = {malloc(sizeof(float) * (size_t)T), malloc(sizeof(float) * (size_t)T)};
  if (!avail[0] || !avail[1]) return 1;
  for (int r = 0; r < runs; r++) {
    seed_run(seed, r);
    int k[2] = {K[0], K[1]}, n[2] = {0, 0};
    double wrong[2] = {0, 0}, got[2] = {0, 0}, above[2] = {0, 0};
    for (int S = T; S >= 1; S--) {
      double p[2] = {min1(k[0] / (q[0] * S)), min1(k[1] / (q[1] * S))}, x[2], coin;
      x[0] = U(); x[1] = U(); coin = U();
      int offer[2] = {x[0] > 1 - p[0], x[1] > 1 - p[1]}, favourite = coin >= .5;
      for (int i = 0; i < 2; i++) {
        wrong[i] += .5 * (p[i] - P[i]) * (p[i] - P[i]) * (1 - p[1 - i] / 2);
        if (!offer[1 - i] || favourite == i) {  // she would accept i's offer
          avail[i][n[i]++] = (float)x[i];
          if (x[i] > 1 - P[i]) above[i] += x[i] - (1 - P[i]);
          if (offer[i]) { k[i]--; got[i] += x[i]; }
        }
      }
    }
    for (int i = 0; i < 2; i++) {
      double v = 1 - P[i], best = topk(avail[i], n[i], K[i]);
      printf("%.8f %.8f%c", best - got[i], wrong[i] + v * k[i] - (K[i] * v + above[i] - best), i ? '\n' : ' ');
    }
  }
  return 0;
}
