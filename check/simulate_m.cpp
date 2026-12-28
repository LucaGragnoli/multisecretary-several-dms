// Regret with m decision makers. Written from scratch as a check of the programs in the repository:
// other random numbers, other tie-breaking, other way to find the best available candidates.
//
//   g++ -O2 -std=c++17 -o simulate_m simulate_m.cpp
//
//   ./simulate_m regret m share policy T runs seed
//       share   part of the candidates that all budgets together cover (m*K/T, before rounding K)
//       policy  fixed       p = min(rho/q, 1)
//               recomputed  p = 1 - (1 - m rho)^(1/m)
//       one line per run, averaged over decision makers:
//       regret, cost of wrong offers, cost of unused positions, benchmark term
//   ./simulate_m errors m share policy T runs seed
//       for S = T/2, T/4, ...: S, mean of s^2, its standard error, mean of d^2, its standard error,
//       share of runs in which all errors have stayed below 0.1 so far (the others count as 0)
//
// Abilities are uniform on [0,1]. A candidate with several offers takes one uniformly at random.
#include <algorithm>
#include <cmath>
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <functional>
#include <string>
#include <vector>

struct Random {  // SplitMix64
  uint64_t state;
  Random(uint64_t seed, uint64_t run) : state(seed) {
    for (int i = 0; i < 3; i++) state = bits() ^ (run * 0xD1342543DE82EF95ULL + i);
  }
  uint64_t bits() {
    uint64_t z = (state += 0x9E3779B97F4A7C15ULL);
    z = (z ^ (z >> 30)) * 0xBF58476D1CE4E5B9ULL;
    z = (z ^ (z >> 27)) * 0x94D049BB133111EBULL;
    return z ^ (z >> 31);
  }
  double uniform() { return (bits() >> 11) * 0x1p-53; }
};

struct Setting {
  int m; long T, K; double alpha, P, q, v; bool recomputed;
  Setting(char **a) {
    m = std::atoi(a[2]); double share = std::atof(a[3]); recomputed = std::string(a[4]) == "recomputed";
    T = std::atol(a[5]);
    alpha = share / m; P = 1 - std::pow(1 - share, 1.0 / m); q = alpha / P; v = 1 - P;
    K = std::lround(alpha * T);
  }
  double offer(long k, long S) const {
    double rho = double(k) / S;
    if (recomputed) return m * rho >= 1 ? 1 : 1 - std::pow(1 - m * rho, 1.0 / m);
    return std::min(rho / q, 1.0);
  }
};

// average of 1/(1 + number of offers from the others), by the integral of prod(1 - p_j t), Gauss-Legendre
double acceptance(const std::vector<double> &p, int i) {
  static const double x[4] = {0.0694318442029737, 0.3300094782075719, 0.6699905217924281, 0.9305681557970263};
  static const double w[4] = {0.1739274225687269, 0.3260725774312731, 0.3260725774312731, 0.1739274225687269};
  double total = 0;  // exact up to degree 7, that is up to m = 8
  for (int g = 0; g < 4; g++) {
    double f = 1;
    for (size_t j = 0; j < p.size(); j++) if ((int)j != i) f *= 1 - p[j] * x[g];
    total += w[g] * f;
  }
  return total;
}

void regret(const Setting &z, int runs, uint64_t seed) {
  // Only abilities within `window` of v are stored. Better ones are added up at once.
  // The K-th best available ability must lie inside, otherwise the program stops.
  double window = std::min(1.0, 25 / std::sqrt((double)z.T)), low = z.v - window, high = z.v + window;
  std::vector<std::vector<double>> near(z.m);
  for (int r = 0; r < runs; r++) {
    Random rng(seed, r);
    std::vector<long> k(z.m, z.K), above(z.m, 0);
    std::vector<double> p(z.m), x(z.m), hired(z.m, 0), top(z.m, 0), wrong(z.m, 0), bound(z.m, z.K * z.v);
    std::vector<int> makers; makers.reserve(z.m);
    for (auto &n : near) n.clear();
    for (long S = z.T; S >= 1; S--) {
      for (int i = 0; i < z.m; i++) p[i] = z.offer(k[i], S);
      makers.clear();
      for (int i = 0; i < z.m; i++) {
        wrong[i] += 0.5 * (p[i] - z.P) * (p[i] - z.P) * acceptance(p, i);
        x[i] = rng.uniform();
        if (x[i] > 1 - p[i]) makers.push_back(i);
      }
      int n = (int)makers.size(), winner = n ? makers[n == 1 ? 0 : (int)(rng.uniform() * n)] : -1;
      for (int i = 0; i < z.m; i++) {
        bool offered = x[i] > 1 - p[i];
        // without an offer from i, the candidate would have accepted one with chance 1/(n+1)
        bool available = i == winner || (!offered && (n == 0 || rng.uniform() * (n + 1) < 1));
        if (!available) continue;
        if (x[i] > z.v) bound[i] += x[i] - z.v;
        if (x[i] > high) { above[i]++; top[i] += x[i]; } else if (x[i] > low) near[i].push_back(x[i]);
      }
      if (winner >= 0) { k[winner]--; hired[winner] += x[winner]; }
    }
    double R = 0, W = 0, U = 0, G = 0;
    for (int i = 0; i < z.m; i++) {
      long rest = z.K - above[i];
      if (rest < 0 || (rest > (long)near[i].size() && low > 0)) { std::fprintf(stderr, "window too small\n"); std::exit(1); }
      rest = std::min<long>(rest, near[i].size());
      std::nth_element(near[i].begin(), near[i].begin() + rest, near[i].end(), std::greater<double>());
      for (long j = 0; j < rest; j++) top[i] += near[i][j];
      R += top[i] - hired[i]; W += wrong[i]; U += z.v * k[i]; G += bound[i] - top[i];
    }
    std::printf("%.8f %.8f %.8f %.8f\n", R / z.m, W / z.m, U / z.m, G / z.m);
  }
}

void errors(const Setting &z, int runs, uint64_t seed) {
  std::vector<long> marks;
  for (long S = z.T / 2; S >= 1; S /= 2) marks.push_back(S);
  std::vector<double> s2(marks.size()), s4(marks.size()), d2(marks.size()), d4(marks.size()), in(marks.size());
  double limit = std::min(0.1, 0.9 * z.q * z.v);
  for (int r = 0; r < runs; r++) {
    Random rng(seed, r);
    std::vector<long> k(z.m, z.K);
    std::vector<double> e(z.m);
    size_t next = 0;
    for (long S = z.T; S >= 1 && next < marks.size(); S--) {
      double s = 0, biggest = 0, d = 0;
      for (int i = 0; i < z.m; i++) s += e[i] = double(k[i]) / S - z.alpha;
      for (int i = 0; i < z.m; i++) for (int j = 0; j < i; j++) {
        double y = e[i] - e[j]; d += y * y; biggest = std::max(biggest, std::fabs(y));
      }
      if (std::fabs(s) > limit || biggest > limit) break;
      if (S == marks[next]) {
        d /= z.m * (z.m - 1) / 2.0;
        s2[next] += s * s; s4[next] += s * s * s * s; d2[next] += d; d4[next] += d * d; in[next]++; next++;
      }
      int n = 0, winner = -1;
      for (int i = 0; i < z.m; i++)
        if (rng.uniform() < z.offer(k[i], S) && rng.uniform() * ++n < 1) winner = i;
      if (winner >= 0) k[winner]--;
    }
  }
  for (size_t j = 0; j < marks.size(); j++) {
    double a = s2[j] / runs, b = d2[j] / runs;
    std::printf("%ld %.10g %.3g %.10g %.3g %.5f\n", marks[j], a, std::sqrt((s4[j] / runs - a * a) / (runs - 1)),
                b, std::sqrt((d4[j] / runs - b * b) / (runs - 1)), in[j] / runs);
  }
}

int main(int n, char **a) {
  if (n != 8 || std::atoi(a[2]) < 2 || std::atoi(a[2]) > 8) {
    std::fprintf(stderr, "usage: simulate_m regret|errors m share fixed|recomputed T runs seed   (m from 2 to 8)\n");
    return 1;
  }
  Setting z(a);
  int runs = std::atoi(a[6]); uint64_t seed = std::strtoull(a[7], nullptr, 10);
  if (std::string(a[1]) == "regret") regret(z, runs, seed); else errors(z, runs, seed);
}
