// Regret when all m decision makers (DMs) use the same policy; finitely many abilities.
//
// usage: levels m P policy T runs seed J a_1..a_J f_1..f_J
//   P       long-run offer probability; the budget is K = round(alpha*T), alpha = (1-(1-P)^m)/m
//   a, f    abilities (decreasing) and their probabilities, independent across DMs
//   policy  0 non-adaptive, 1 Budget-Ratio, 2 Adaptive-Index, 3 Adaptive-Index with learned
//           acceptance rate, 4 Adaptive-Index with visible budgets, 5 re-centred Budget-Ratio
// output, one line per run: regret per DM, unused positions per DM
//
// A candidate with several offers takes one at random. Regret compares with the best K
// candidates who would have accepted, given the rivals' actual offers.
#include <math.h>
#include <stdio.h>
#include <stdlib.h>
#include "rng.h"
#define MAXM 16
#define MAXJ 8

int main(int argc, char **v) {
  if (argc < 8) return 1;
  int m = atoi(v[1]); double P = atof(v[2]); int policy = atoi(v[3]);
  int T = atoi(v[4]), runs = atoi(v[5]); uint64_t seed = strtoull(v[6], 0, 10); int J = atoi(v[7]);
  if (m > MAXM || J > MAXJ || argc != 8 + 2 * J) return 1;
  double a[MAXJ], f[MAXJ], F[MAXJ + 1];  // F[j] = probability of something better than level j
  F[0] = 0;
  for (int j = 0; j < J; j++) { a[j] = atof(v[8 + j]); f[j] = atof(v[8 + J + j]); F[j + 1] = F[j] + f[j]; }

  double q = (1 - pow(1 - P, m)) / (m * P);  // chance that an offer is accepted
  double alpha = q * P;
  double b = 1 - m * P * pow(1 - P, m - 1) / (1 - pow(1 - P, m));
  int K = (int)llround(alpha * T);
  int marginal = 0;
  while (marginal < J - 1 && P > F[marginal + 1] + 1e-12) marginal++;

  int left[MAXM], type[MAXM]; long avail[MAXM][MAXJ], hired[MAXM][MAXJ];
  double qhat[MAXM], n[MAXM], taste[MAXM]; char offer[MAXM];

  for (int r = 0; r < runs; r++) {
    seed_run(seed, r);
    for (int i = 0; i < m; i++) {
      left[i] = K; qhat[i] = q; n[i] = 20;
      for (int j = 0; j < J; j++) avail[i][j] = hired[i][j] = 0;
    }
    for (int t = 0; t < T; t++) {
      double S = T - t, mean = 0, joint = 0;
      if (policy == 4) {  // offer probability at which everyone would spend the average budget
        for (int i = 0; i < m; i++) mean += left[i];
        mean /= m * S;
        double z = 1 - m * mean;
        joint = z <= 0 ? 1.5 : 1 - pow(z, 1.0 / m);
      }
      double best = -1; int winner = -1;
      for (int i = 0; i < m; i++) {
        double rho = left[i] / S, x = U();
        int j = 0;
        while (j < J - 1 && x >= F[j + 1]) j++;
        type[i] = j;
        double w = (x - F[j]) / f[j];  // uniform within the level, used to split it
        int o = 0;
        if (left[i] > 0) {
          if (policy == 1 || policy == 5) {
            double threshold = j == 0 ? 0 : q * (F[j] + .5 * f[j]);
            if (policy == 5 && j == marginal) threshold = alpha;
            if (policy == 5 && j < marginal) threshold = 0;
            o = rho >= threshold || (rho >= q && policy == 1);
          } else {
            double share = policy == 0 ? P : policy == 2 ? rho / q : policy == 3 ? rho / qhat[i]
                         : joint + (rho - mean) / (q * (1 + (m > 1 ? b / (m - 1) : 0)));
            o = F[j] + w * f[j] < share;
          }
        }
        offer[i] = o;
        taste[i] = U();
        if (o && taste[i] > best) { best = taste[i]; winner = i; }
      }
      for (int i = 0; i < m; i++) {
        if (winner < 0 || i == winner || taste[i] > best) avail[i][type[i]]++;
        if (policy == 3 && offer[i]) {
          n[i] += 1; qhat[i] += ((i == winner) - qhat[i]) / n[i];
          if (qhat[i] < .02) qhat[i] = .02;
        }
      }
      if (winner >= 0) { hired[winner][type[winner]]++; left[winner]--; }
    }
    double loss = 0, unused = 0;
    for (int i = 0; i < m; i++) {
      long room = K;
      for (int j = 0; j < J; j++) {
        long g = avail[i][j] < room ? avail[i][j] : room;
        loss += a[j] * g; room -= g; loss -= a[j] * hired[i][j];
      }
      unused += left[i];
    }
    printf("%.6f %.2f\n", loss / m, unused / m);
  }
  return 0;
}
