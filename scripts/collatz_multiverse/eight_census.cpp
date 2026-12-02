// Assign the sixteen masks in ascending order to frequency ranks. Within a
// tie only its first unused rank is available. The complement reverses ties.
#include <algorithm>
#include <array>
#include <cassert>
#include <cstdint>
#include <iostream>

using Bits = std::uint64_t;
using Row = std::array<int, 16>;
constexpr int impossible = 100000;
struct Prices {
  int direct, inverse, sum;
};
Prices add(Prices a, Prices b) {
  return {a.direct + b.direct, a.inverse + b.inverse, a.sum + b.sum};
}

int cutoff, base[2], build[61], capture[61], unhosted[2];
Bits roots[2], parents[61];
Row counts, first, end_rank, reversed;
int saving[2][16][16], rank_code[2][16], raw[2];
Bits pads[2][16][16];
Prices gains[16][16], memo[1 << 16];
int stamp[1 << 16], generation, choices[16];

int price(int polarity, Bits hosted) {
  Bits required = roots[polarity];
  int chars = raw[polarity] - unhosted[polarity];
  // Parents are smaller. Completing an assignment can only add hosted
  // constants, replacing a longer build and possibly removing its parents.
  while (required) {
    int value = 63 - __builtin_clzll(required);
    Bits bit = Bits(1) << value;
    required ^= bit;
    if (hosted & bit)
      chars += capture[value];
    else {
      chars += build[value];
      required |= parents[value];
    }
  }
  return chars;
}

int available(int mask, int used) {
  int vacant = choices[mask] & ~used;
  // A preceding rank must be filled unless this rank starts a new tie.
  int starts = 0;
  for (int j = 0; j < 16; j = end_rank[j])
    starts |= 1 << j;
  return vacant & (starts | (used << 1));
}

Prices remaining(int mask, int used) {
  if (mask == 16)
    return {};
  if (stamp[used] == generation)
    return memo[used];
  Prices least{impossible, impossible, impossible};
  for (int ranks = available(mask, used); ranks; ranks &= ranks - 1) {
    int j = __builtin_ctz(ranks);
    auto p = add(gains[j][mask], remaining(mask + 1, used | (1 << j)));
    least = {std::min(least.direct, p.direct),
             std::min(least.inverse, p.inverse), std::min(least.sum, p.sum)};
  }
  stamp[used] = generation;
  return memo[used] = least;
}

bool exceeds(int mask, int used, Prices paid, Bits direct, Bits inverse) {
  Prices loss = add(paid, remaining(mask, used));
  if (raw[0] - loss.direct <= cutoff || raw[1] - loss.inverse <= cutoff ||
      raw[0] + raw[1] - loss.sum < 2 * (cutoff + 1))
    return false;
  if (mask >= 10 && mask % 3 == 1) {
    if (std::min(price(0, direct), price(1, inverse)) <= cutoff)
      return false;
    if (mask == 16)
      return true;
  }
  for (int ranks = available(mask, used); ranks; ranks &= ranks - 1) {
    int j = __builtin_ctz(ranks);
    if (exceeds(mask + 1, used | (1 << j), add(paid, gains[j][mask]),
                direct | pads[0][j][mask], inverse | pads[1][j][mask]))
      return true;
  }
  return false;
}

// Relax mask uniqueness across ties. Each tie still requires an increasing
// sequence; dp[m] prices its cheapest prefix using only masks below m.
bool group_bound(int weight) {
  int loss = 0;
  for (int start = 0; start < 16; start = end_rank[start]) {
    int dp[17] = {};
    for (int j = start; j < end_rank[start]; j++) {
      int previous = dp[0];
      dp[0] = impossible;
      for (int m = 0; m < 16; m++) {
        int old = dp[m + 1];
        int gain =
            weight * gains[j][m].direct + (2 - weight) * gains[j][m].inverse;
        dp[m + 1] = std::min(dp[m], choices[m] & (1 << j) ? previous + gain
                                                          : impossible);
        previous = old;
      }
    }
    loss += dp[16];
  }
  return weight * raw[0] + (2 - weight) * raw[1] - loss < 2 * (cutoff + 1);
}

bool check_pair(int a, int b) {
  // Mask 1 takes the last code directly, mask 14 in the complement.
  for (int polarity = 0; polarity < 2; polarity++) {
    int top = polarity ? b : a, code = 0;
    raw[polarity] = base[polarity] + 14;
    for (int r = 0; r < 16; r++) {
      int j = polarity ? reversed[r] : r;
      if (j == top)
        continue;
      raw[polarity] -= (code == 0 ? 14 : code <= 2 ? 1 : 0) * counts[j];
      rank_code[polarity][j] = code++;
    }
    rank_code[polarity][top] = 15;
  }
  std::fill_n(choices, 16, 0);
  for (int j = 0; j < 16; j++) {
    int lo = j - first[j], hi = 16 - end_rank[j] + j;
    for (auto [r, m] : {std::pair{a, 1}, std::pair{b, 14}}) {
      if (first[r] != first[j])
        continue;
      if (j >= r)
        lo = std::max(lo, m + j - r);
      if (j <= r)
        hi = std::min(hi, m + j - r);
    }
    if (lo > hi)
      return false;
    for (int m = lo; m <= hi; m++) {
      if ((j == a) != (m == 1) || (j == b) != (m == 14))
        continue;
      choices[m] |= 1 << j;
      int d = saving[0][rank_code[0][j]][m], i = saving[1][rank_code[1][j]][m];
      gains[j][m] = {d, i, d + i};
      for (int p = 0; p < 2; p++) {
        int shift = 4 + 4 * rank_code[p][j];
        pads[p][j][m] = shift < 64 ? Bits(m ^ (p ? 0 : 15)) << shift : 0;
      }
    }
  }
  if (group_bound(1) || group_bound(2) || group_bound(0))
    return false;
  generation++;
  return exceeds(0, 0, {}, 0, 0);
}

int main() {
  std::cin >> cutoff >> base[0] >> base[1];
  for (int value = 3; value <= 60; value++) {
    int factor, addend;
    std::cin >> factor >> addend >> build[value] >> capture[value];
    assert(build[value] >= capture[value] && capture[value] >= 0);
    for (int parent : {factor, addend})
      if (parent > 2)
        parents[value] |= Bits(1) << parent;
  }
  for (int p = 0; p < 2; p++) {
    roots[p] = Bits(1) << (48 + p);
    for (int j = 1; j < 16; j++)
      roots[p] |= Bits(1) << (4 * j);
    unhosted[p] = price(p, 0);
    for (auto &row : saving[p])
      for (int &v : row)
        std::cin >> v;
  }
  int shapes;
  std::cin >> shapes;
  for (int shape = 0; shape < shapes; shape++) {
    for (int &v : counts)
      std::cin >> v;
    assert(std::cin);
    for (int i = 0; i < 16;) {
      int e = i + 1;
      while (e < 16 && counts[e] == counts[i])
        e++;
      for (int j = i; j < e; j++) {
        first[j] = i;
        end_rank[j] = e;
        reversed[j] = i + e - 1 - j;
      }
      i = e;
    }
    for (int a = 0; a < 16; a++)
      for (int b = 0; b < 16; b++)
        if (a != b && check_pair(a, b))
          return 1;
  }
  std::cout << shapes << "\n";
}
