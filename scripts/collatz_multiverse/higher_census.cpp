// Two finite censuses cover every mean cell frequency at arities >= 11.
#include "rank_shapes.hpp"
#include <cassert>
#include <cstdint>
#include <iostream>

using Bits = std::uint64_t;
constexpr int ten_max = 11685;

// Normalize to mean sixteen. A rank above the mean by t forces one polarity
// to give it code zero. The next two eligible ranks together have frequency
// at least 2*(S-2*f0)/14, because they lead the remaining fourteen ranks.
void full_support(const int caps[2]) {
  constexpr int max_offset = 14;
  assert(7 * (std::max(caps[0], caps[1]) - 256 + 14 - ten_max) <=
         96 * (max_offset + 1));
  int checked = 0;
  for (int boundaries = 0; boundaries < (1 << 15); boundaries++) {
    Counts counts{};
    auto ten = representatives(256, boundaries, counts);
    Counts gap{};
    int minimum_sum = 0;
    for (int j = 1; j < 16; j++) {
      gap[j] = gap[j - 1] + ((boundaries >> (j - 1)) & 1);
      minimum_sum += gap[j];
    }
    // Deficits from the largest count sum to 16*t. Later suffix increments
    // preserve the first four ranks, so only their reachable totals matter.
    bool reachable[16 * max_offset + 1] = {true};
    for (int j = 3; j < 15; j++)
      if (boundaries & (1 << j))
        for (int r = 15 - j; r <= 16 * max_offset; r++)
          reachable[r] |= reachable[r - (15 - j)];
    std::vector<Discounts> frontier;
    for (int t = 0; t <= max_offset; t++) {
      int room = 16 * t - minimum_sum;
      if (room < 0)
        continue;
      for (int x = 0; x <= ((boundaries & 1) ? room / 15 : 0); x++)
        for (int y = 0; y <= ((boundaries & 2) ? (room - 15 * x) / 14 : 0); y++)
          for (int z = 0;
               z <= ((boundaries & 4) ? (room - 15 * x - 14 * y) / 13 : 0);
               z++) {
            if (!reachable[room - 15 * x - 14 * y - 13 * z])
              continue;
            for (int i = 0; i < 4; i++)
              counts[i] = 16 + t - gap[i] - (i > 0 ? x : 0) - (i > 1 ? y : 0) -
                          (i > 2 ? z : 0);
            auto d = discounts(counts);
            if (std::any_of(frontier.begin(), frontier.end(),
                            [&](const auto &old) { return dominates(old, d); }))
              continue;
            frontier.erase(std::remove_if(frontier.begin(), frontier.end(),
                                          [&](const auto &old) {
                                            return dominates(d, old);
                                          }),
                           frontier.end());
            frontier.push_back(d);
          }
    }
    for (const auto &d : frontier) {
      for (int a = 0; a < 4; a++)
        for (int b = 0; b < 4; b++) {
          if (a == b && a < 3)
            continue;
          if (std::min(caps[0] - d[a], caps[1] - d[b]) <= ten_max)
            continue;
          // The ten-input census bounded the unhosted cell array too.
          assert(std::any_of(ten.begin(), ten.end(), [&](const auto &old) {
            return old[a] <= d[a] && old[b] <= d[b];
          }));
        }
      checked++;
    }
  }
  assert(checked == 52632);
}

struct CommonTop {
  int raw[10][2]{}, build[64]{}, capture[64]{};
  Bits parents[64]{};

  int closure(Bits required, Bits pads) const {
    int chars = 0;
    while (required) {
      int x = 63 - __builtin_clzll(required);
      Bits bit = Bits(1) << x;
      required ^= bit;
      if (pads & bit)
        chars += capture[x];
      else {
        chars += build[x];
        required |= parents[x];
      }
    }
    return chars;
  }

  int price(const Counts &order, const Counts &frequency, int k, int top,
            int p) const {
    Counts masks{};
    for (int start = 0; start < k - 1;) {
      int end = start + 1;
      while (end < k - 1 && frequency[order[start]] == frequency[order[end]])
        end++;
      for (int r = start; r < end; r++)
        masks[r] = order[p ? start + end - 1 - r : r];
      start = end;
    }
    masks[k - 1] = top;
    Bits roots = (Bits(1) << (48 + p)) | (Bits(1) << 31) | (Bits(1) << 63);
    for (int v : {4, 8, 16, 32})
      roots |= Bits(1) << v;
    for (int j = 1; j < k; j++)
      roots |= Bits(1) << (4 * j);
    Bits pads = 0;
    int ones = 0, discount = -14;
    for (int j = 0; j < k; j++) {
      int m = masks[j] ^ (15 * p);
      pads |= Bits(15 ^ m) << (4 + 4 * j);
      ones += __builtin_popcount((unsigned)m);
      discount += (j == 0 ? 14 : j <= 2 ? 1 : 0) * frequency[masks[j]];
    }
    return raw[k][p] + 13 * (ones - 2 * k) - discount - closure(roots, 0) +
           closure(roots, pads);
  }

  int maximum() const {
    int peak = 0;
    for (int support = 1; support < 65536; support++) {
      int k = __builtin_popcount((unsigned)support);
      if (k < 4 || k > 9)
        continue;
      int height[2] = {5, 5};
      for (int m = 0; m < 16; m++)
        if (support & (1 << m))
          for (int p : {0, 1})
            if (int v = m ^ (15 * p))
              height[p] = std::min(height[p], 32 - __builtin_clz((unsigned)v));
      for (int top = 1; top < 15; top++) {
        if (!(support & (1 << top)) ||
            32 - __builtin_clz((unsigned)top) != height[0] ||
            32 - __builtin_clz((unsigned)(top ^ 15)) != height[1])
          continue;
        Counts order{}, frequency{};
        int n = 0;
        for (int m = 0; m < 16; m++)
          if (m != top && (support & (1 << m)))
            order[n++] = m;
        do {
          // Descending mask numbers force a strict frequency drop. Every
          // other boundary may tie. Minimize non-top counts, placing the
          // balance on the common top, whose code >=3 pays no discount.
          int required = 0;
          for (int j = 0; j < n - 1; j++)
            if (order[j] > order[j + 1])
              required |= 1 << j;
          int optional = ((1 << (n - 1)) - 1) ^ required;
          for (int subset = optional;; subset = (subset - 1) & optional) {
            int boundaries = subset | required, v = 1, total = 0;
            for (int j = n - 1; j >= 0; j--) {
              v += (boundaries >> j) & 1;
              frequency[order[j]] = v;
              total += v;
            }
            frequency[top] = 2048 - total;
            peak = std::max(peak, std::min(price(order, frequency, k, top, 0),
                                           price(order, frequency, k, top, 1)));
            if (!subset)
              break;
          }
        } while (std::next_permutation(order.begin(), order.begin() + n));
      }
    }
    return peak;
  }
};

int main() {
  int caps[2];
  std::cin >> caps[0] >> caps[1];
  CommonTop table;
  for (int k = 1; k <= 9; k++)
    for (int &v : table.raw[k])
      std::cin >> v;
  for (int i = 3; i <= 63; i++) {
    int a, b;
    std::cin >> a >> b >> table.build[i] >> table.capture[i];
    for (int parent : {a, b})
      if (parent > 2)
        table.parents[i] |= Bits(1) << parent;
  }
  assert(std::cin);
  full_support(caps);
  assert(table.maximum() == 70488);
}
