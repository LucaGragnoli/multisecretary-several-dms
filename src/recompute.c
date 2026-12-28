// m decision makers, abilities uniform on [0,1]. Each one uses one of two policies.
//   F  fixed acceptance rate:  p = rho / q                  (Adaptive-Index as in Theorem 1)
//   R  recomputed:             p = 1 - (1 - m rho)^(1/m)    (the long-run formula, with rho in place of alpha)
// rho = positions left / candidates left. An offer goes to the best share p of candidates.
//
// usage: recompute exact P policies num den Tmax
//          Two decision makers, dynamic programming, no simulation. The budget is num/den per candidate.
//          output, for every T that is a multiple of den: T, cost of wrong offers, cost of unused positions
//        recompute paths P policies T runs seed
//          Simulation; `policies` has one letter per decision maker, for example RR or FR.
//          output, one line per run and decision maker: which one, regret measured directly, regret from
//          the formula (less noisy), benchmark term, unused positions, and, with two decision makers,
//          her total ability minus what she would get if both always offered with probability P (less noisy)
//        recompute spread P policies T runs seed
//          Simulation, both with the same policy. output, for S = T/2, T/4, ...: S, mean square of the sum
//          and of the difference of the two budget ratios (each minus alpha), share of runs still close
#include <math.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include "rng.h"
#define MAXM 8

static double root(double x, int m) {  // sqrt is exact to the last digit on every machine, pow is not
  return m == 2 ? sqrt(x) : m == 4 ? sqrt(sqrt(x)) : pow(x, 1.0 / m);
}
static double offer(char policy, double rho, double q, int m) {
  if (policy == 'F') return rho < q ? rho / q : 1;
  return m * rho < 1 ? 1 - root(1 - m * rho, m) : 1;
}

static void exact(double P, const char *policy, int num, int den, int Tmax) {
  double q = 1 - P / 2, v = 1 - P;
  size_t n = (size_t)((long)num * Tmax / den) + 1;
  // cost to come with k1, k2 positions left: A wrong offers, B unused; summed over both
  double *A = calloc(n * n, 8), *B = malloc(8 * n * n), *C = malloc(8 * n * n), *D = malloc(8 * n * n);
  double *p = malloc(8 * n), *r = malloc(8 * n);
  if (!A || !B || !C || !D || !p || !r) exit(1);
  for (size_t i = 0; i < n; i++) for (size_t j = 0; j < n; j++) B[i * n + j] = v * (double)(i + j);
  for (int S = 1; S <= Tmax; S++) {
    for (size_t k = 0; k < n; k++) {
      p[k] = offer(policy[0], (double)k / S, q, 2); r[k] = offer(policy[1], (double)k / S, q, 2);
    }
    for (size_t i = 0; i < n; i++) {
      double p1 = p[i], c1 = .5 * (p1 - P) * (p1 - P);
      double *a = A + i * n, *b = B + i * n, *a1 = i ? a - n : a, *b1 = i ? b - n : b;
      for (size_t j = 0; j < n; j++) {
        double p2 = r[j], h1 = p1 * (1 - p2 / 2), h2 = p2 * (1 - p1 / 2), h0 = 1 - h1 - h2;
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

// chance that a candidate would accept i's offer, given how often the others make offers:
// the average of 1/(1 + number of other offers)
static double available(const double *p, int m, int i) {
  if (m == 2) return 1 - p[1 - i] / 2;
  double c[MAXM] = {1}, a = 0; int n = 0;
  for (int j = 0; j < m; j++) if (j != i) {
    for (int k = ++n; k > 0; k--) c[k] = c[k] * (1 - p[j]) + c[k - 1] * p[j];
    c[0] *= 1 - p[j];
  }
  for (int k = 0; k <= n; k++) a += c[k] / (k + 1);
  return a;
}

static void paths(double P, const char *policy, int T, int runs, uint64_t seed) {
  int m = (int)strlen(policy);
  if (m < 2 || m > MAXM) exit(1);
  double v = 1 - P, alpha = (1 - pow(1 - P, m)) / m, q = alpha / P;
  int K = (int)llround(alpha * T);
  float *pool = malloc(sizeof(float) * (size_t)T * m);
  if (!pool) exit(1);
  for (int r = 0; r < runs; r++) {
    seed_run(seed, r);
    int k[MAXM], n[MAXM]; double wrong[MAXM], got[MAXM], bound[MAXM], both = 0;
    for (int i = 0; i < m; i++) { k[i] = K; n[i] = 0; wrong[i] = got[i] = 0; bound[i] = K * v; }
    for (int S = T; S >= 1; S--) {
      double p[MAXM], x[MAXM], liking[MAXM]; int offers[MAXM];
      for (int i = 0; i < m; i++) p[i] = offer(policy[i], (double)k[i] / S, q, m);
      for (int i = 0; i < m; i++) {
        wrong[i] += .5 * (p[i] - P) * (p[i] - P) * available(p, m, i);
      }
      both += (p[0] - P) * (p[1] - P);
      for (int i = 0; i < m; i++) { x[i] = U(); offers[i] = x[i] > 1 - p[i]; }
      for (int i = 0; i < m; i++) liking[i] = U();
      for (int i = 0; i < m; i++) {
        int accepts = 1;
        for (int j = 0; j < m; j++) if (j != i && offers[j] && liking[j] > liking[i]) accepts = 0;
        if (!accepts) continue;
        pool[(size_t)i * T + n[i]++] = (float)x[i];
        if (x[i] > v) bound[i] += x[i] - v;
        if (offers[i]) { k[i]--; got[i] += x[i]; }
      }
    }
    for (int i = 0; i < m; i++) {
      double best = topk(pool + (size_t)i * T, n[i], K), gap = bound[i] - best, cost = wrong[i] + v * k[i];
      // The rival's extra offers follow, on average, from the positions that both leave unused:
      // each hires k - unused in total, and hires are q e1 - (P/2) e2 - e1 e2 / 2 beyond alpha per candidate.
      double extra = (P / 2 * (both / 2 - k[i]) + q * (both / 2 - k[1 - i % 2])) / v;
      printf("%d %.8f %.8f %.8f %d %.8f\n", i, best - got[i], cost - gap, gap, k[i],
             m == 2 ? -P * P / 4 * extra - cost : 0);
    }
  }
}

static void spread(double P, const char *policy, int T, int runs, uint64_t seed) {
  double q = 1 - P / 2, alpha = P * q, ss[64] = {0}, dd[64] = {0}, in[64] = {0};
  int K = (int)llround(alpha * T), at[64], marks = 0;
  double range = fmin(.1, .9 * (1 - 2 * alpha));
  for (int S = T / 2; S >= 1 && marks < 64; S /= 2) at[marks++] = S;
  for (int r = 0; r < runs; r++) {
    seed_run(seed, r);
    int k1 = K, k2 = K, z = 0;
    for (int S = T; S >= 1; S--) {
      double r1 = (double)k1 / S, r2 = (double)k2 / S, s = r1 + r2 - 2 * alpha, d = r1 - r2;
      if (fabs(s) > range || fabs(d) > range) break;  // no longer close
      if (z < marks && S == at[z]) { ss[z] += s * s; dd[z] += d * d; in[z++]++; }
      double p1 = offer(policy[0], r1, q, 2), p2 = offer(policy[1], r2, q, 2);
      double h1 = p1 * (1 - p2 / 2), h2 = p2 * (1 - p1 / 2), u = U();
      if (u < h1) k1--; else if (u < h1 + h2) k2--;
    }
  }
  for (int j = 0; j < marks; j++) printf("%d %.10g %.10g %.6f\n", at[j], ss[j] / runs, dd[j] / runs, in[j] / runs);
}

int main(int c, char **a) {
  if (c != 7) return 1;
  double P = atof(a[2]);
  if (!strcmp(a[1], "exact")) exact(P, a[3], atoi(a[4]), atoi(a[5]), atoi(a[6]));
  else if (!strcmp(a[1], "paths")) paths(P, a[3], atoi(a[4]), atoi(a[5]), strtoull(a[6], 0, 10));
  else if (!strcmp(a[1], "spread")) spread(P, a[3], atoi(a[4]), atoi(a[5]), strtoull(a[6], 0, 10));
  else return 1;
  return 0;
}
