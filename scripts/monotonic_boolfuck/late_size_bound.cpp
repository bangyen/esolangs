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
// Price the ordinary prefix and use a width-aware suffix after it.
int main(int argc, char **argv) {
  int n = atoi(argv[1]), D = atoi(argv[2]), cap2 = atoi(argv[3]),
      M = argc > 6 ? atoi(argv[6]) : D + 2, P = M + 3;
  int target = argc > 4 ? atoi(argv[4]) : 0;
  int mark = argc > 5 ? atoi(argv[5]) : 0, stop = n - 2 - mark;
  int minimum_width = argc > 7 ? atoi(argv[7]) : 0;
  int r = M + 1, size = r * 3 * (D + 1) * r, layers = minimum_width ? 2 : 1;
  // A band this wide must introduce a clean child. Each dirty double
  // before it spends a dirty reference beyond the parent's first.
  const int wide_band = 213, first_limit = 2 * (D - wide_band + 2) + 1;
  // Suffix prices distinguish whether the first clean rank is bounded
  // by first_limit. A known clean parent introduces both clean children.
  vector<int> suffix_cache(2 * n * r * (D + 1), -1);
  auto discount = [](int m, int u, int remaining) {
    int first = 2 * (remaining - m + 2) + 1, rise = first + 2;
    if (u - 1 <= rise)
      return 0;
    int clean = max(0, 2 * m - remaining - 2);
    int late = clamp((clean + rise + first) / 2, rise, u - 1);
    return clean * (u - 1 - late) + (late - rise) * (late - first);
  };
  auto at = [&](int depth, int m, int rem, int early) -> int & {
    return suffix_cache[(2 * (depth * r + m) + early) * (D + 1) + rem];
  };
  for (int depth = n - 1; depth >= 0; --depth)
    for (int rem = 0; rem <= D; ++rem)
      for (int m = 1; m <= min(M, depth == n - 1 ? 4 : rem + 2); ++m) {
        int fixed = fixed_price(m, P);
        if (depth == n - 1) {
          at(depth, m, rem, 0) = at(depth, m, rem, 1) =
              fixed + min(4, 2 * m) * (2 + P) + P + 18;
          continue;
        }
        int cap = rem + 2;
        if (depth == n - 4)
          cap = min(cap, 2 + mark + (rem - mark + 4 * (cap2 - 2)) / 2);
        if (depth == n - 3)
          cap = min(cap, cap2);
        if (depth == n - 2)
          cap = 4;
        int base = rem > 0 ? at(depth, m, rem - 1, 0) : -1;
        int early = rem > 0 ? at(depth, m, rem - 1, 1) : -1;
        for (int u = 1; u <= min(2 * m, cap); ++u) {
          int newrem = depth < stop ? rem - max(0, m - 2 - u) : rem;
          if (depth < n - 2 && u > newrem + 2)
            continue;
          int penalty = depth < stop ? discount(m, u, rem) : 0;
          int next_early = depth < stop && m >= wide_band;
          int end = at(depth + 1, u, newrem, next_early);
          base = max(base, fixed + (targets(m, u) - penalty) * (u + P) + end);
          int clean_penalty = 0;
          if (depth < stop && first_limit >= 0) {
            int limit = first_limit + min(first_limit, rem - m + 2) + 1;
            clean_penalty = max(0, u - 1 - limit) * max(0, 2 * m - rem - 2);
          }
          early = max(early, fixed +
                                 (targets(m, u) - max(penalty, clean_penalty)) *
                                     (u + P) +
                                 end);
        }
        at(depth, m, rem, 0) = base;
        at(depth, m, rem, 1) = early;
      }
  auto suffix = [&](int depth, int width, int rem, int early) {
    return at(depth, width, rem, early);
  };
  auto index = [=](int m, int c, int loss, int first, int wide) {
    return wide * size + ((m * 3 + c) * (D + 1) + loss) * r + first + 1;
  };
  vector<int> prev(size * layers, -1), next(size * layers, -1);
  int root = index(1, 0, D, -1, 0);
  prev[root] = 0;
  vector<int> active{root}, touched;
  for (int depth = 1; depth <= stop; ++depth) {
    int cap = depth == n - 2 ? cap2 : 1 << depth;
    for (int item : active) {
      int id = item % size, wide = item / size, first = id % r - 1;
      id /= r;
      int loss = id % (D + 1);
      id /= D + 1;
      int c = id % 3, m = id / 3;
      int past = prev[item];
      prev[item] = -1;
      if (past < 0 || target && past + suffix(depth - 1, m, loss,
                                              c && first <= first_limit) <
                                    target)
        continue;
      int fixed = past + fixed_price(m, P);
      int child_cap =
          depth == n - 3
              ? min(cap, 2 + mark + (loss - mark + 4 * (cap2 - 2)) / 2)
              : cap;
      for (int u = 1; u <= min({2 * m, child_cap, M}); ++u)
        for (int e = c ? 2 : 0; e <= min(2, u); ++e) {
          int dirty = u - e, stride = u + P, intro = u * (u - 1) / 2;
          for (int q = max(m - c, dirty); q <= min(loss, 2 * (m - c)); ++q) {
            int repeats = 2 * m - q - e, doubles = q - (m - c);
            if (repeats < 0 || m - c - doubles > 2 * e * dirty ||
                doubles > dirty * dirty)
              continue;
            int newloss = loss - (q - dirty), base = intro;
            int newwide = wide || (minimum_width && u >= minimum_width);
            if (minimum_width && !newwide &&
                (newloss + 2 < minimum_width || depth == stop))
              continue;
            int future = suffix(depth, u, newloss, m >= wide_band);
            int cap = targets(m, u) - discount(m, u, loss);
            int bcap = c ? min(u - 1, first + min(doubles, first) + 1) : u - 1;
            auto clean_price = [&](int a) {
              if (e == 0)
                return repeats ? -1 : 0;
              if (e == 1)
                return repeats * a;
              int low = max({0, c - 1, repeats - (2 * dirty + c - 1)});
              int allowance = 3 + 2 * doubles - c;
              int high = min(bcap, allowance + repeats);
              if (low > repeats || high <= a)
                return -1;
              int split = allowance + low, limit = min(high, split);
              int peak = limit > a ? low * a + (repeats - low) * limit : -1;
              int start = max(a + 1, split);
              if (start <= high) {
                int b = clamp((repeats + allowance + a) / 2, start, high);
                int low = b - allowance;
                peak = max(peak, low * a + (repeats - low) * b);
              }
              return peak;
            };
            int latest = min(u - 1, 2 * doubles + 1);
            if (e == 2)
              latest = min(latest, bcap - 1);
            int dirty_repeats = q - dirty;
            int rep_cap = 2 * e + doubles + (doubles > 0) - 1;
            int dirty_upper = dirty_repeats * (u - 1);
            if (e && rep_cap > 0) {
              int whole = dirty_repeats / rep_cap,
                  tail = dirty_repeats % rep_cap;
              dirty_upper = rep_cap * whole * (2 * u - 1 - whole) / 2 +
                            tail * (u - 1 - whole);
            }
            int clean_upper = clean_price(latest);
            if (latest < 0 || clean_upper < 0)
              continue;
            int ranked_upper = intro + dirty_upper + clean_upper;
            if (target &&
                fixed + min(cap, ranked_upper) * stride + future < target)
              continue;
            auto update = [&](int a, int charge) {
              int proposed = fixed + (base + charge) * stride;
              // Reject the successor at its attainable rank, before storing it.
              if (target &&
                  proposed + suffix(depth, u, newloss, e && a <= first_limit) <
                      target)
                return;
              int key = index(u, e, newloss, a, newwide);
              int &value = next[key];
              if (value < 0)
                touched.push_back(key);
              value = max(value, proposed);
            };
            if (e == 0) {
              if (repeats == 0)
                update(-1, (q - dirty) * (u - 1));
              continue;
            }
            int frontier = -1;
            for (int a = latest; a >= 0; --a) {
              int clean = clean_price(a);
              if (clean < 0)
                continue;
              if (target &&
                  fixed + (intro + dirty_upper + clean) * stride + future <
                      target)
                break;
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
              charge += clean;
              if (charge > frontier) {
                frontier = charge;
                update(a, charge);
              }
            }
          }
        }
    }
    sort(touched.rbegin(), touched.rend());
    vector<int> peak(r, -1);
    int group = -1;
    active.clear();
    for (int item : touched) {
      int signature = item / (r * (D + 1));
      if (signature != group) {
        fill(peak.begin(), peak.end(), -1);
        group = signature;
      }
      int rank = item % r, &value = next[item];
      if (value <= peak[rank]) {
        value = -1;
        continue;
      }
      active.push_back(item);
      for (int earlier = rank; earlier >= 0 && peak[earlier] < value; --earlier)
        peak[earlier] = value;
    }
    touched.clear();
    if (active.empty())
      break;
    prev.swap(next);
  }
  int best = 0;
  for (int m = 1; m <= M; ++m)
    for (int c = 0; c <= 2; ++c)
      for (int loss = 0; loss <= D; ++loss)
        for (int first = -1; first < m; ++first) {
          int value = prev[index(m, c, loss, first, layers - 1)];
          if (value < 0)
            continue;
          best = max(best,
                     value + suffix(stop, m, loss, c && first <= first_limit));
        }
  cout << n << ' ' << D << ' ' << cap2 << ' ' << best << endl;
}
