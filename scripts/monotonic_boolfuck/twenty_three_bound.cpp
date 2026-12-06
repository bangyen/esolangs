#include <algorithm>
#include <array>
#include <cstdlib>
#include <iostream>
#include <utility>
#include <vector>
using namespace std;
int targets(int m, int u) { return u * (u - 1) / 2 + (2 * m - u) * (u - 1); }
int fixed_price(int m, int p) {
  int stride = m + p;
  return m * (stride + 1) + m * (19 - 2 * m) +
         (2 * stride - 1) * m * (m + 1) / 2;
}
// Replay the ordinary prefix, then charge remaining bands with a width-aware
// upper bound. A marked height-three band uses only the coarse tail price.
int main(int argc, char **argv) {
  int n = atoi(argv[1]), D = atoi(argv[2]), cap2 = atoi(argv[3]), M = D + 2,
      P = M + 3;
  int target = argc > 4 ? atoi(argv[4]) : 0;
  int mark = argc > 5 ? atoi(argv[5]) : 0, stop = n - 2 - mark;
  int r = M + 1, size = r * 3 * (D + 1) * r;
  vector<int> suffix_cache(n * r * (D + 1), -1);
  auto discount = [](int m, int u, int remaining) {
    int first = 2 * (remaining - m + 2) + 1, rise = first + 2;
    if (u - 1 <= rise)
      return 0;
    int clean = max(0, 2 * m - remaining - 2);
    int late = clamp((clean + rise + first) / 2, rise, u - 1);
    return clean * (u - 1 - late) + (late - rise) * (late - first);
  };
  auto at = [&](int depth, int m, int rem) -> int & {
    return suffix_cache[(depth * r + m) * (D + 1) + rem];
  };
  // A repeated dirty child spends one unit beyond its first occurrence.
  for (int depth = n - 1; depth >= 0; --depth)
    for (int rem = 0; rem <= D; ++rem)
      for (int m = 1; m <= min(M, depth == n - 1 ? 4 : rem + 2); ++m) {
        int fixed = fixed_price(m, P);
        if (depth == n - 1) {
          at(depth, m, rem) = fixed + min(4, 2 * m) * (2 + P) + P + 18;
          continue;
        }
        int cap = rem + 2;
        if (depth == n - 4)
          cap = min(cap, 2 + mark + (rem - mark + 4 * (cap2 - 2)) / 2);
        if (depth == n - 3)
          cap = min(cap, cap2);
        if (depth == n - 2)
          cap = 4;
        int best = rem > 0 ? at(depth, m, rem - 1) : -1;
        for (int u = 1; u <= min(2 * m, cap); ++u) {
          int newrem = depth < stop ? rem - max(0, m - 2 - u) : rem;
          if (depth < n - 2 && u > newrem + 2)
            continue;
          int ranks = targets(m, u) - (depth < stop ? discount(m, u, rem) : 0);
          best = max(best, fixed + ranks * (u + P) + at(depth + 1, u, newrem));
        }
        at(depth, m, rem) = best;
      }
  auto suffix = [&](int depth, int width, int rem) {
    return at(depth, width, rem);
  };
  auto index = [=](int m, int c, int loss, int first) {
    return ((m * 3 + c) * (D + 1) + loss) * r + first + 1;
  };
  vector<int> prev(size, -1), next(size, -1);
  prev[index(1, 0, D, -1)] = 0;
  for (int depth = 1; depth <= stop; ++depth) {
    fill(next.begin(), next.end(), -1);
    int cap = depth == n - 2 ? cap2 : 1 << depth;
    for (int m = 1; m <= M; ++m)
      for (int c = 0; c <= 2; ++c)
        for (int loss = 0; loss <= D; ++loss)
          for (int first = -1; first < m; ++first) {
            int past = prev[index(m, c, loss, first)];
            if (past < 0 ||
                target && past + suffix(depth - 1, m, loss) < target)
              continue;
            int fixed = past + fixed_price(m, P);
            int child_cap =
                depth == n - 3
                    ? min(cap, 2 + mark + (loss - mark + 4 * (cap2 - 2)) / 2)
                    : cap;
            for (int u = 1; u <= min({2 * m, child_cap, M}); ++u)
              for (int e = c ? 2 : 0; e <= min(2, u); ++e) {
                int dirty = u - e, stride = u + P, intro = u * (u - 1) / 2;
                for (int q = max(m - c, dirty); q <= min(loss, 2 * (m - c));
                     ++q) {
                  int repeats = 2 * m - q - e, doubles = q - (m - c);
                  if (repeats < 0 || m - c - doubles > 2 * e * dirty ||
                      doubles > dirty * dirty)
                    continue;
                  int newloss = loss - (q - dirty), base = intro;
                  int future = suffix(depth, u, newloss);
                  if (target &&
                      fixed + targets(m, u) * stride + future < target)
                    continue;
                  // Charge the attainable first-use ranks before keeping a
                  // successor.
                  auto update = [&](int a, int charge) {
                    int proposed = fixed + (base + charge) * stride;
                    if (target && proposed + future < target)
                      return;
                    int &value = next[index(u, e, newloss, a)];
                    value = max(value, proposed);
                  };
                  if (e == 0) {
                    if (repeats == 0)
                      update(-1, (q - dirty) * (u - 1));
                    continue;
                  }
                  int bcap =
                      c ? min(u - 1, first + min(doubles, first) + 1) : u - 1;
                  int frontier = -1;
                  for (int a = min(u - 1, 2 * doubles + 1); a >= 0; --a) {
                    int late = doubles - a / 2;
                    int late_limit = 2 * e + late + (late > 0) - 1;
                    int left = q - dirty;
                    int take = min(left, (u - a - 1) * late_limit);
                    int full = take / late_limit, part = take % late_limit;
                    int charge = late_limit * full * (2 * u - 1 - full) / 2 +
                                 part * (u - 1 - full);
                    left -= take;
                    int early_limit = 2 * e + doubles + (doubles > 0) - 1;
                    if (left > a * early_limit)
                      continue;
                    full = left / early_limit;
                    part = left % early_limit;
                    charge += early_limit * full * (2 * a - 1 - full) / 2 +
                              part * (a - 1 - full);
                    if (e == 1) {
                      charge += repeats * a;
                    } else {
                      int low = max(0, c - 1), allowance = 3 + 2 * doubles - c;
                      int high = min(bcap, allowance + repeats);
                      if (low > repeats || high <= a)
                        continue;
                      int split = allowance + low, limit = min(high, split);
                      int peak =
                          limit > a ? low * a + (repeats - low) * limit : -1;
                      int start = max(a + 1, split);
                      if (start <= high) {
                        int b =
                            clamp((repeats + allowance + a) / 2, start, high);
                        int low = b - allowance;
                        peak = max(peak, low * a + (repeats - low) * b);
                      }
                      charge += peak;
                    }
                    if (charge > frontier) {
                      frontier = charge;
                      update(a, charge);
                    }
                  }
                }
              }
          }
    for (int m = 1; m <= M; ++m)
      for (int c = 0; c <= 2; ++c) {
        vector<int> peak(r, -1);
        for (int loss = D; loss >= 0; --loss)
          for (int first = m - 1; first >= -1; --first) {
            int &value = next[index(m, c, loss, first)];
            if (value <= peak[first + 1]) {
              value = -1;
              continue;
            }
            for (int i = first + 1; i >= 0 && peak[i] < value; --i)
              peak[i] = value;
          }
      }
    prev.swap(next);
  }
  int best = 0;
  for (int m = 1; m <= M; ++m)
    for (int c = 0; c <= 2; ++c)
      for (int loss = 0; loss <= D; ++loss)
        for (int first = -1; first < m; ++first) {
          int value = prev[index(m, c, loss, first)];
          if (value < 0)
            continue;
          best = max(best, value + suffix(stop, m, loss));
        }
  cout << n << ' ' << D << ' ' << cap2 << ' ' << best << endl;
}
