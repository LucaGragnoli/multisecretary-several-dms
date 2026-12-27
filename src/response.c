// What one decision maker gains by hiring more or fewer than her rivals expect.
// Abilities are uniform on [0,1]. Rivals keep adjusting their offers to reach a target.
//
// usage: response path m P target budget speed seed
//          Average paths. Random search over 40-piece offer probabilities.
//          output: value of always offering with probability P, best value found, best path
//        response sim m T P target her_p her_target speed runs seed
//          Simulation. Everyone offers with probability p + speed*(budget ratio - target).
//          output: her value per candidate, its standard error, a rival's value, her hires / T
#include <math.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#define N 40
#define MAXM 32

// xoshiro256**, seeded once per call
static uint64_t s[4];
static inline uint64_t rotl(uint64_t x, int k) { return (x << k) | (x >> (64 - k)); }
static inline double U(void) {
  uint64_t r = rotl(s[1] * 5, 7) * 9, t = s[1] << 17;
  s[2] ^= s[0]; s[3] ^= s[1]; s[1] ^= s[2]; s[0] ^= s[3]; s[2] ^= t; s[3] = rotl(s[3], 45);
  return (r >> 11) * 0x1.0p-53;
}
static void seed_once(uint64_t x) {
  for (int i = 0; i < 4; i++) {
    x += 0x9e3779b97f4a7c15ULL; uint64_t z = x;
    z = (z ^ (z >> 30)) * 0xbf58476d1ce4e5b9ULL; z = (z ^ (z >> 27)) * 0x94d049bb133111ebULL;
    s[i] = z ^ (z >> 31);
  }
}
static double clip(double x) { return x < 0 ? 0 : x > 1 ? 1 : x; }

static double path_value(const double *p, int m, double P, double target, double budget, double speed) {
  int steps = 1000; double dt = 1.0 / steps, B = budget, R = target, V = 0;
  for (int k = 0; k < steps; k++) {
    double left = 1 - k * dt, pr = R > 0 ? clip(P + speed * (R / left - target)) : 0, x = p[k * N / steps], w = 1;
    for (int j = 0; j < m - 1; j++) w *= 1 - pr;
    double q = pr > 1e-9 ? (1 - w * (1 - pr)) / (m * pr) : 1, h = x * q;
    if (h * dt > B) { x *= B / (h * dt); h = x * q; }
    double hr = (1 - (1 - x) * w - h) / (m - 1);
    if (hr * dt > R) hr = R / dt;
    B -= h * dt; R -= hr * dt; V += (x - x * x / 2) * q * dt;
  }
  return V;
}

static int search(char **v) {
  int m = atoi(v[2]); double P = atof(v[3]), target = atof(v[4]), budget = atof(v[5]), speed = atof(v[6]);
  seed_once(strtoull(v[7], 0, 10));
  double best = 0, best_path[N] = {0}, constant[N];
  for (int start = 0; start < 12; start++) {
    double p[N], u0 = U(), u1 = U(); int cut = U() * N;
    for (int i = 0; i < N; i++) p[i] = start == 0 ? P : start < 6 ? (i < cut ? u0 : u1) : U();
    double V = path_value(p, m, P, target, budget, speed);
    for (int it = 0; it < 6000; it++) {
      double old[N]; memcpy(old, p, sizeof p);
      double size = .3 * pow(.003, it / 6000.);
      int from = U() * N;
      double c1 = U(), c2 = U();  // two statements: C does not fix the order within one
      int len = 1 + (int)(c1 * (c2 < .5 ? 3 : N));
      double d = size * (2 * U() - 1);
      for (int i = from; i < from + len && i < N; i++) p[i] = clip(p[i] + d);
      double W = path_value(p, m, P, target, budget, speed);
      if (W > V) V = W; else memcpy(p, old, sizeof p);
    }
    if (V > best) { best = V; memcpy(best_path, p, sizeof p); }
  }
  for (int i = 0; i < N; i++) constant[i] = P;
  printf("%.6f %.6f", path_value(constant, m, P, target, budget, speed), best);
  for (int i = 0; i < N; i++) printf(" %.3f", best_path[i]);
  printf("\n");
  return 0;
}

static int simulate(char **v) {
  int m = atoi(v[2]); long T = atol(v[3]);
  double P = atof(v[4]), target = atof(v[5]), her_p = atof(v[6]), her_target = atof(v[7]), speed = atof(v[8]);
  int runs = atoi(v[9]); seed_once(strtoull(v[10], 0, 10));
  if (m > MAXM) return 1;
  double sum = 0, sum2 = 0, rivals = 0, hires = 0;
  for (int r = 0; r < runs; r++) {
    double left[MAXM], hers = 0, others = 0;
    for (int i = 0; i < m; i++) left[i] = floor((i ? target : her_target) * T + 1e-6);
    double start = left[0];
    for (long t = 0; t < T; t++) {
      int offers = 0, winner = -1; double xw = 0, inv = 1.0 / (T - t);
      for (int i = 0; i < m; i++) {
        double x = U();
        if (left[i] < .5) continue;
        double p = (i ? P : her_p) + speed * (left[i] * inv - (i ? target : her_target));
        if (x > 1 - p) { offers++; if (offers == 1 || U() * offers < 1) { winner = i; xw = x; } }
      }
      if (winner >= 0) { left[winner] -= 1; if (winner == 0) hers += xw; else others += xw; }
    }
    hers /= T; others /= (double)T * (m - 1);
    sum += hers; sum2 += hers * hers; rivals += others; hires += (start - left[0]) / T;
  }
  double mean = sum / runs;
  printf("%.7f %.7f %.7f %.6f\n", mean, sqrt((sum2 / runs - mean * mean) / (runs - 1)), rivals / runs, hires / runs);
  return 0;
}

int main(int argc, char **v) {
  if (argc == 8 && !strcmp(v[1], "path")) return search(v);
  if (argc == 11 && !strcmp(v[1], "sim")) return simulate(v);
  fprintf(stderr, "see the usage note in response.c\n");
  return 1;
}
