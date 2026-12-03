// Assign the sixteen masks in ascending order to frequency ranks. Within a
// tie only its first unused rank is available. The complement reverses ties.
#include "rank_shapes.hpp"
#include <algorithm>
#include <array>
#include <cassert>
#include <cstdint>
#include <iostream>
#include <vector>

using Bits = std::uint64_t;
using Row = std::array<int, 16>;
constexpr int impossible = 100000;
struct Prices {
  int direct, inverse, sum;
};
Prices add(Prices a, Prices b) {
  return {a.direct + b.direct, a.inverse + b.inverse, a.sum + b.sum};
}

int cutoff, base[2], build[64], capture[64], unhosted[2];
Bits roots[2], parents[64];
Row first, end_rank, reversed;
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

int starts;
int available(int mask, int used) {
  int vacant = choices[mask] & ~used;
  // A preceding rank must be filled unless this rank starts a new tie.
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

// For a given mask assignment, only the discounts of codes 0, 1 and 2
// vary across histograms with the same ties. Keep both polarity discounts
// together: their separate minima may require different histograms.

struct Alternatives {
  std::vector<std::pair<int, int>> penalties;
  int direct, inverse, joint;
};
Alternatives alternatives[4][4];
Alternatives *current;
bool viable(int direct, int inverse) {
  for (auto [d, i] : current->penalties)
    if (direct - d > cutoff && inverse - i > cutoff)
      return true;
  return false;
}

bool exceeds(int mask, int used, Prices paid, Bits direct, Bits inverse) {
  Prices loss = add(paid, remaining(mask, used));
  if (raw[0] - loss.direct <= cutoff || raw[1] - loss.inverse <= cutoff ||
      raw[0] + raw[1] - current->joint - loss.sum < 2 * (cutoff + 1))
    return false;
  if (mask >= 10 && mask % 3 == 1) {
    if (!viable(price(0, direct), price(1, inverse)))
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
  return weight * raw[0] + (2 - weight) * raw[1] -
             (weight == 1 ? current->joint : 0) - loss <
         2 * (cutoff + 1);
}

bool check_pair(int a, int b) {
  current = &alternatives[std::min(a, 3)][std::min(b, 3)];
  // Mask 1 takes the last code directly, mask 14 in the complement.
  for (int polarity = 0; polarity < 2; polarity++) {
    int top = polarity ? b : a, code = 0;
    raw[polarity] =
        base[polarity] - (polarity ? current->inverse : current->direct);
    for (int r = 0; r < 16; r++) {
      int j = polarity ? reversed[r] : r;
      if (j == top)
        continue;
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

void prepare(const std::vector<Discounts> &cases) {
  for (int a = 0; a < 4; a++)
    for (int b = 0; b < 4; b++) {
      auto &alt = alternatives[a][b];
      auto &pairs = alt.penalties;
      pairs.clear();
      alt.direct = alt.inverse = alt.joint = impossible;
      for (const auto &d : cases) {
        pairs.emplace_back(d[a], d[b]);
        alt.direct = std::min(alt.direct, d[a]);
        alt.inverse = std::min(alt.inverse, d[b]);
      }
      std::sort(pairs.begin(), pairs.end());
      int size = 0, least = impossible;
      for (auto [x, y] : pairs)
        if (y < least) {
          least = y;
          x -= alt.direct;
          y -= alt.inverse;
          pairs[size++] = {x, y};
          alt.joint = std::min(alt.joint, x + y);
        }
      pairs.resize(size);
    }
}
bool check_group(const Row &tie_shape, const std::vector<Discounts> &cases) {
  starts = 0;
  for (int i = 0; i < 16;) {
    int e = i + 1;
    while (e < 16 && tie_shape[e] == tie_shape[i])
      e++;
    starts |= 1 << i;
    for (int j = i; j < e; j++) {
      first[j] = i;
      end_rank[j] = e;
      reversed[j] = i + e - 1 - j;
    }
    i = e;
  }
  prepare(cases);
  for (int a = 0; a < 16; a++)
    for (int b = 0; b < 16; b++)
      if (a != b && check_pair(a, b))
        return true;
  return false;
}
// The same tie boundaries admit the same assignments of masks to ranks.
// For each choice of top masks the nine-input maximum supplies an upper
// bound after correcting both discounts. Keep only cases still above cutoff.
bool covered(const Discounts &ten, const std::vector<Discounts> &nine,
             int lifted, int direct, int inverse) {
  for (int a = 0; a < 4; a++)
    for (int b = 0; b < 4; b++) {
      if (a == b && a != 3)
        continue;
      if (std::min(direct - ten[a], inverse - ten[b]) <= cutoff)
        continue;
      bool bounded = std::any_of(nine.begin(), nine.end(), [&](const auto &d) {
        return lifted + std::max(d[a] - ten[a], d[b] - ten[b]) <= cutoff;
      });
      if (!bounded)
        return false;
    }
  return true;
}
int main(int argc, char **argv) {
  assert(argc == 2);
  int arity = std::atoi(argv[1]);
  assert(arity >= 8 && arity <= 10);
  std::cin >> cutoff >> base[0] >> base[1];
  for (int value = 3; value <= (arity == 10 ? 63 : 60); value++) {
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
    // At nine inputs the extra address weight 64 needs 31 and 2.
    // Line 64 is bit zero of the top code (mask 1), so 64 always builds.
    if (arity >= 9)
      roots[p] |= Bits(1) << 31;
    if (arity == 10)
      roots[p] |= Bits(1) << 63;
    unhosted[p] = price(p, 0);
    for (auto &row : saving[p])
      for (int &v : row)
        std::cin >> v;
  }
  int shapes = 0, lifted = 0, direct = 0, inverse = 0;
  if (arity == 10)
    std::cin >> lifted >> direct >> inverse;
  assert(std::cin);
  for (int boundaries = 0; boundaries < (1 << 15); boundaries++) {
    Counts base_counts{};
    auto cases = representatives(1 << (arity - 2), boundaries, base_counts);
    shapes += cases.size();
    if (arity == 10) {
      Counts smaller{};
      auto nine = representatives(128, boundaries, smaller);
      cases.erase(std::remove_if(cases.begin(), cases.end(),
                                 [&](const auto &d) {
                                   return covered(d, nine, lifted, direct,
                                                  inverse);
                                 }),
                  cases.end());
    }
    if (!cases.empty() && check_group(base_counts, cases))
      return 1;
  }
  std::cout << shapes << "\n";
}
