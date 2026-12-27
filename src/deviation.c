// Best possible deviation, by dynamic programming over the rivals' remaining budget.
// She sees that budget. Each of her own hires is charged mu.
//
// usage: deviation m T P alpha mu response speed J a_1 f_1 .. a_J f_J     (J = 0: uniform abilities)
//   Rivals at budget ratio rho offer with probability P*(rho/alpha)^response, rising to 1 at
//   rho = 1/m. If speed > 0 they use P + speed*(rho - alpha) instead.
// output: her optimal expected value
//
// Exact for m = 2. For m >= 3 it is an approximation in which all rivals share one ratio.
#include <math.h>
#include <stdio.h>
#include <stdlib.h>
static int J;
static double a[16], f[16];

// max over p of G(p) - y*p, with G(p) the total ability in her best share p
static double surplus(double y) {
  if (J == 0) { double p = 1 - y; p = p < 0 ? 0 : p > 1 ? 1 : p; return p - p * p / 2 - y * p; }
  double z = 0;
  for (int j = 0; j < J; j++) if (a[j] > y) z += f[j] * (a[j] - y);
  return z;
}

int main(int argc, char **v) {
  if (argc < 9) return 1;
  int m = atoi(v[1]), T = atoi(v[2]);
  double P = atof(v[3]), alpha = atof(v[4]), mu = atof(v[5]), response = atof(v[6]), speed = atof(v[7]);
  J = atoi(v[8]);
  if (J > 16 || argc != 9 + 2 * J) return 1;
  for (int j = 0; j < J; j++) { a[j] = atof(v[9 + 2 * j]); f[j] = atof(v[10 + 2 * j]); }
  int K = (int)floor(alpha * T + 1e-9);
  double *V = calloc(K + 1, 8), *N = calloc(K + 1, 8);
  if (!V || !N) return 1;
  double top = 1.0 / m, from = (alpha + top) / 2, at = P * pow(from / alpha, response);
  for (int t = 1; t <= T; t++) {
    for (int B = 0; B <= K; B++) {
      double rho = (double)B / t, p;
      if (speed > 0) p = B ? P + speed * (rho - alpha) : 0;
      else {
        p = B ? (response == 1 ? P * rho / alpha : P * pow(rho / alpha, response)) : 0;
        if (rho > from) { double z = at + (1 - at) * (rho - from) / (top - from); if (z > p) p = z; }
      }
      p = p < 0 ? 0 : p > 1 ? 1 : p;
      double w = 1;
      for (int j = 0; j < m - 1; j++) w *= 1 - p;
      double q = p > 1e-7 ? (1 - w * (1 - p)) / (m * p) : 1;
      // a rival hires with probability A - D*x when she offers with probability x
      double A = (1 - w) / (m - 1), D = (q - w) / (m - 1), d = B ? V[B - 1] - V[B] : 0;
      N[B] = q * surplus(mu + D * d / q) + A * d + V[B];
    }
    double *z = V; V = N; N = z;
  }
  printf("%.6f\n", V[K]);
  return 0;
}
