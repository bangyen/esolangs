// Representatives of positive histograms of sixteen masks with a fixed sum.
#include <algorithm>
#include <array>
#include <vector>

using Counts = std::array<int, 16>;
using Discounts = std::array<int, 4>;

Discounts discounts(const Counts &counts) {
  Discounts d{};
  for (int skip = 0; skip < 4; skip++) {
    d[skip] = -14;
    int code = 0;
    for (int j = 0; j < 4; j++)
      if (j != skip)
        d[skip] += counts[j] * (code++ == 0 ? 14 : 1);
  }
  return d;
}

bool dominates(const Discounts &a, const Discounts &b) {
  for (int i = 0; i < 4; i++)
    if (a[i] > b[i])
      return false;
  return true;
}

// Every histogram starts at the least positive counts with these ties.
// Its remaining cells increment whole prefixes ending at tie boundaries.
std::vector<Discounts> representatives(int slots, int boundaries,
                                       Counts &base) {
  int room = slots;
  for (int j = 15; j >= 0; j--) {
    base[j] = j == 15 ? 1 : base[j + 1] + ((boundaries >> j) & 1);
    room -= base[j];
  }
  if (room < 0)
    return {};
  // Every prefix of length >=4 raises all four discounts by exactly 16.
  // For each remaining total only the fewest such increments can maximize size.
  std::vector<int> least(room + 1, slots + 1);
  least[0] = 0;
  for (int length = 4; length <= 16; length++) {
    if (length != 16 && !(boundaries & (1 << (length - 1))))
      continue;
    for (int t = length; t <= room; t++)
      least[t] = std::min(least[t], 1 + least[t - length]);
  }
  std::vector<Discounts> frontier;
  for (int ones = 0; ones <= ((boundaries & 1) ? room : 0); ones++)
    for (int twos = 0; twos <= ((boundaries & 2) ? (room - ones) / 2 : 0);
         twos++)
      for (int threes = 0;
           threes <= ((boundaries & 4) ? (room - ones - 2 * twos) / 3 : 0);
           threes++) {
        int large = least[room - ones - 2 * twos - 3 * threes];
        if (large > slots)
          continue;
        Counts counts = base;
        counts[0] += ones + twos + threes;
        counts[1] += twos + threes;
        counts[2] += threes;
        Discounts d = discounts(counts);
        for (int &v : d)
          v += 16 * large;
        if (std::any_of(frontier.begin(), frontier.end(),
                        [&](const auto &old) { return dominates(old, d); }))
          continue;
        frontier.erase(
            std::remove_if(frontier.begin(), frontier.end(),
                           [&](const auto &old) { return dominates(d, old); }),
            frontier.end());
        frontier.push_back(d);
      }
  return frontier;
}
