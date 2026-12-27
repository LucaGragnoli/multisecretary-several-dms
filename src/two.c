// Two decision makers, both using Adaptive-Index, abilities uniform on [0,1].
//
// usage: two exact P num den Tmax
//          Dynamic programming, no simulation. The budget is num/den per candidate.
//          output, for every T that is a multiple of den: T, cost of wrong offers, cost of unused positions
//        two paths P T runs seed
//          Simulation. output, one line per run: regret measured directly, regret from the formula
//          in the proof (less noisy), benchmark term, unused positions
//        two spread P T runs seed
//          Simulation. output, for S = T/2, T/4, ...: S, mean square of the sum and of the difference
//          of the two budget ratios (each minus alpha), share of runs that have stayed close so far
//
// Everything is per decision maker. In the proof:
//   regret = cost of wrong offers + cost of unused positions - benchmark term  (on average)
#include <math.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include "rng.h"

static double min1(double x) { return x < 1 ? x : 1; }

static void exact(double P, int num, int den, int Tmax) {
  double q = 1 - P / 2, v = 1 - P;
  size_t n = (size_t)((long)num * Tmax / den) + 1;
  // cost to come with k1, k2 positions left: A wrong offers, B unused; summed over both
  double *A = calloc(n * n, 8), *B = malloc(8 * n * n), *C = malloc(8 * n * n), *D = malloc(8 * n * n);
  double *p = malloc(8 * n);
  if (!A || !B || !C || !D || !p) exit(1);
  for (size_t i = 0; i < n; i++) for (size_t j = 0; j < n; j++) B[i * n + j] = v * (double)(i + j);
  for (int S = 1; S <= Tmax; S++) {
    for (size_t k = 0; k < n; k++) p[k] = min1((double)k / (q * S));
    for (size_t i = 0; i < n; i++) {
      double p1 = p[i], c1 = .5 * (p1 - P) * (p1 - P);
      double *a = A + i * n, *b = B + i * n, *a1 = i ? a - n : a, *b1 = i ? b - n : b;
      for (size_t j = 0; j < n; j++) {
        double p2 = p[j], h1 = p1 * (1 - p2 / 2), h2 = p2 * (1 - p1 / 2), h0 = 1 - h1 - h2;
        size_t l = j ? j - 1 : 0;
        C[i * n + j] = c1 * (1 - p2 / 2) + .5 * (p2 - P) * (p2 - P) * (1 - p1 / 2)
                     + h0 * a[j] + h1 * a1[j] + h2 * a[l];
        D[i * n + j] = h0 * b[j] + h1 * b1[j] + h2 * b[l];
      }
    }
    double *t = A; A = C; C = t; t = B; B = D; D = t;
    if (S % den == 0) {
      size_t k = (size_t)((long)num * S / den);
      printf("%d %.10f %.10f\n", S, A[k * n + k] / 2, B[k * n + k] / 2);
    }
  }
}

// sum of the k largest of a[0..n-1]
static double topk(float *a, int n, int k) {
  double z = 0;
  if (k < n) {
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
  } else k = n;
  for (int i = 0; i < k; i++) z += a[i];
  return z;
}

static void paths(double P, int T, int runs, uint64_t seed) {
  double q = 1 - P / 2, v = 1 - P;
  int K = (int)llround(P * q * T);
  float *avail[2] = {malloc(sizeof(float) * (size_t)T), malloc(sizeof(float) * (size_t)T)};
  if (!avail[0] || !avail[1]) exit(1);
  for (int r = 0; r < runs; r++) {
    seed_run(seed, r);
    int k[2] = {K, K}, n[2] = {0, 0};
    double wrong = 0, got = 0, bound = 2 * K * v;
    for (int S = T; S >= 1; S--) {
      double p[2] = {min1(k[0] / (q * S)), min1(k[1] / (q * S))}, x[2], coin;
      wrong += .5 * (p[0] - P) * (p[0] - P) * (1 - p[1] / 2) + .5 * (p[1] - P) * (p[1] - P) * (1 - p[0] / 2);
      x[0] = U(); x[1] = U(); coin = U();
      int offer[2] = {x[0] > 1 - p[0], x[1] > 1 - p[1]}, favourite = coin >= .5;
      for (int i = 0; i < 2; i++) if (!offer[1 - i] || favourite == i) {  // she would accept i's offer
        avail[i][n[i]++] = (float)x[i];
        if (x[i] > v) bound += x[i] - v;
        if (offer[i]) { k[i]--; got += x[i]; }
      }
    }
    double best = topk(avail[0], n[0], K) + topk(avail[1], n[1], K), unused = k[0] + k[1], gap = bound - best;
    printf("%.8f %.8f %.8f %.1f\n", (best - got) / 2, (wrong + v * unused - gap) / 2, gap / 2, unused / 2);
  }
}

static void spread(double P, int T, int runs, uint64_t seed) {
  double q = 1 - P / 2, alpha = P * q, ss[64] = {0}, dd[64] = {0}, in[64] = {0};
  int K = (int)llround(alpha * T), at[64], marks = 0;
  for (int S = T / 2; S >= 1 && marks < 64; S /= 2) at[marks++] = S;
  for (int r = 0; r < runs; r++) {
    seed_run(seed, r);
    int k1 = K, k2 = K, z = 0;
    for (int S = T; S >= 1; S--) {
      double r1 = (double)k1 / S, r2 = (double)k2 / S, s = r1 + r2 - 2 * alpha, d = r1 - r2;
      if (fabs(s) > .1 || fabs(d) > .1) break;  // no longer close
      if (z < marks && S == at[z]) { ss[z] += s * s; dd[z] += d * d; in[z++]++; }
      double p1 = min1(r1 / q), p2 = min1(r2 / q), h1 = p1 * (1 - p2 / 2), h2 = p2 * (1 - p1 / 2), u = U();
      if (u < h1) k1--; else if (u < h1 + h2) k2--;
    }
  }
  for (int j = 0; j < marks; j++) printf("%d %.10g %.10g %.6f\n", at[j], ss[j] / runs, dd[j] / runs, in[j] / runs);
}

int main(int c, char **a) {
  if (c != 6) return 1;
  double P = atof(a[2]);
  if (!strcmp(a[1], "exact")) exact(P, atoi(a[3]), atoi(a[4]), atoi(a[5]));
  else if (!strcmp(a[1], "paths")) paths(P, atoi(a[3]), atoi(a[4]), strtoull(a[5], 0, 10));
  else if (!strcmp(a[1], "spread")) spread(P, atoi(a[3]), atoi(a[4]), strtoull(a[5], 0, 10));
  else return 1;
  return 0;
}
