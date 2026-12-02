#include <algorithm>
#include <array>
#include <cassert>
#include <iostream>
#include <limits>
#include <string>
#include <vector>
using namespace std;
int N, M, F;
const int price[] = {0,  18, 27, 15, 23, 11, 43, 31,
                     32, 43, 20, 40, 20, 31, 40, 8};
struct Rank {
  array<int, 183> prefix{};
  int len, better, bad, refund;
};
int w;
Rank rankof(int a, int cap, int y) {
  int q[16];
  int refund = 0;
  for (int i = 0; i < 16; i++) {
    q[i] = (i == w ? y : min(price[i], cap));
    refund += price[i] - q[i];
  }
  vector<int> v;
  for (int i = 1; i < 15; i++)
    for (int j = 1; j < 15; j++)
      if (i != j && !(i == w && j == a))
        v.push_back(q[i] + q[j]);
  sort(v.rbegin(), v.rend());
  Rank h;
  h.len = v.size();
  h.bad = 8 + *max_element(q, q + 16);
  h.refund = refund;
  h.better = 0;
  for (int j = 0; j < h.len; j++) {
    h.prefix[j + 1] = h.prefix[j] + v[j];
    h.better += v[j] >= h.bad;
  }
  return h;
}
struct Price {
  Rank h;
  int forced;
};
vector<Price> opts[16];
int bound(int a, int c, int k, int r, int stop) {
  int best = numeric_limits<int>::max();
  for (const auto &op : opts[a + 1]) {
    auto &h = op.h;
    int m = M - (a == -1 ? 0 : r);
    int bad = min(k - (a == 0 ? r : 0), max(0, m - r * h.better));
    int g = m - bad;
    if (g > r * h.len)
      return -1000000;
    int d = g / r, e = g % r;
    int v = F + c - (c - 1) * price[w] + r * op.forced + h.refund * c +
            bad * h.bad + h.prefix[d] * r;
    if (e)
      v += e * (h.prefix[d + 1] - h.prefix[d]);
    best = min(best, v);
    if (best <= stop)
      break;
  }
  return best;
}
int main(int argc, char **argv) {
  const int arity = argc == 3 ? stoi(argv[1]) : 15;
  N = 1 << (arity - 2);
  M = N / 2;
  F = 15 * arity + 7 + 20 * N;
  int best = argc == 3 ? stoi(argv[2]) : 428681;
  for (w = 1; w < 15; w++) {
    for (auto &op : opts)
      op.clear();
    for (int a = -1; a < 15; a++) {
      if (a == w)
        continue;
      for (int t : {40, 32, 35, 38, 43, 31, 42}) {
        for (int y : {t, t - 1, t + 1, price[w] + 8}) {
          if (a < 0 && y != t)
            continue;
          opts[a + 1].push_back(
              {rankof(a, t, y),
               a < 0 ? 0 : y + (a == 0 ? 8 : min(price[a], t))});
        }
      }
    }
    vector<int> order;
    for (int i = 1; i < 15; i++)
      if (i != w)
        order.push_back(price[i]);
    sort(order.rbegin(), order.rend());
    for (int c = 2; c <= M; c++) {
      vector<int> pre(N - c + 1);
      for (int j = 0; j < N - c; j++)
        pre[j + 1] = pre[j] + (j / c < 13 ? order[j / c] : 8);
      for (int k = 0; k <= N - c; k++) {
        int slots = N - c - k, base = F + c + price[w] + 8 * k,
            single = base + pre[slots];
        if (single <= best)
          break;
        for (int r = 1; r <= (c + 1) / 2; r++) {
          int sav = r == 1 ? 0 : 29 * (r - 1) - r - 3;
          if (single - sav <= best)
            break;
          int b = min(single, bound(-1, c, k, r, best + sav));
          if (b - sav <= best)
            continue;
          if (r == 1) {
            best = max(best, b);
            continue;
          }
          if (r <= k) {
            int v = max(b - 36 * (r - 1) + r + 3,
                        min(b, bound(0, c, k, r, best + sav)) - sav);
            if (v > best)
              cout << v << " " << w << " " << 0 << " " << c << " " << k << " "
                   << r << endl;
          }
          for (int a = 1; a < 15; a++) {
            if (a == w || r > slots)
              continue;
            int save = (21 + price[a]) * (r - 1) - r - 3;
            int u = min(b, base + pre[slots - r] + r * price[a]) - save;
            if (u > best) {
              // The verifier reserves the selected octet with w as one
              // endpoint.
              assert(u - 10 * (r - 1) <= best);
              int v = min(u, bound(a, c, k, r, best + save) - save);
              if (v > best)
                cout << v << " " << w << " " << a << " " << c << " " << k << " "
                     << r << endl;
            }
          }
        }
      }
    }
    cout << w << " " << best << endl;
  }
}
