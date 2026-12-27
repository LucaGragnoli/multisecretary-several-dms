// xoshiro256+ generator, seeded from (seed, run). No library random numbers are used,
// so the stream is the same on every machine.
#include <stdint.h>
static uint64_t s[4];
static inline uint64_t rotl(uint64_t x, int k) { return (x << k) | (x >> (64 - k)); }
static inline uint64_t next(void) {
  uint64_t r = s[0] + s[3], t = s[1] << 17;
  s[2] ^= s[0]; s[3] ^= s[1]; s[1] ^= s[2]; s[0] ^= s[3]; s[2] ^= t; s[3] = rotl(s[3], 45);
  return r;
}
static inline double U(void) { return (next() >> 11) * 0x1.0p-53; }  // uniform on [0,1)
static void seed_run(uint64_t seed, uint64_t run) {
  uint64_t z = seed * 1000003ULL + run;
  for (int i = 0; i < 4; i++) {
    z += 0x9e3779b97f4a7c15ULL;
    uint64_t x = z;
    x = (x ^ (x >> 30)) * 0xbf58476d1ce4e5b9ULL;
    x = (x ^ (x >> 27)) * 0x94d049bb133111ebULL;
    s[i] = x ^ (x >> 31);
  }
  for (int i = 0; i < 20; i++) next();
}
