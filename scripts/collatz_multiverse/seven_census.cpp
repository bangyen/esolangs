// Exact cell-histogram census for the seven-input source proof.
#include <algorithm>
#include <cassert>
#include <cstdint>
#include <cstdio>
#include <cstdlib>

using Mask = std::uint64_t;
Mask bit(int n) { return Mask(1) << n; }

int base[2][2], all_build_chars[2][2], frequency[16], winner[16], best,
    distinct, omitted;
Mask roots[2][2], parent[64], parent_union[8][256];
int build_chars[64], capture_chars[64], build_sum[8][256], capture_sum[8][256];
long long histograms;
void read_costs() {
  auto input = stdin;
  for (auto &required : base)
    for (int &x : required)
      assert(fscanf(input, "%d", &x) == 1);
  int constant, factor, addend, build_cost, capture_cost;
  while (fscanf(input, "%d%d%d%d%d", &constant, &factor, &addend, &build_cost,
                &capture_cost) == 5) {
    parent[constant] =
        (factor > 2 ? bit(factor) : 0) | (addend > 2 ? bit(addend) : 0);
    build_chars[constant] = build_cost;
    capture_chars[constant] = capture_cost;
  }
  for (int index = 0; index < 8; index++)
    for (int mask = 1; mask < 256; mask++) {
      int offset = __builtin_ctz(mask), rest = mask & (mask - 1);
      parent_union[index][mask] =
          parent_union[index][rest] | parent[8 * index + offset];
      build_sum[index][mask] =
          build_sum[index][rest] + build_chars[8 * index + offset];
      capture_sum[index][mask] =
          capture_sum[index][rest] + capture_chars[8 * index + offset];
    }
  for (int mask_count = 15; mask_count <= 16; mask_count++)
    for (int polarity_index = 0; polarity_index < 2; polarity_index++) {
      Mask required = bit(48 + polarity_index);
      for (int index = 1; index < mask_count; index++)
        required |= bit(4 * index);
      roots[mask_count - 15][polarity_index] = required;
      for (int index = 60; index >= 3; index--)
        if (required & bit(index)) {
          all_build_chars[mask_count - 15][polarity_index] +=
              build_chars[index];
          required |= parent[index];
        }
    }
}

int polarity(int polarity_index, const int *order) {
  int flip = 15 * polarity_index, top = -1;
  for (int index = 0; index < distinct; index++) {
    int symbol = order[index] ^ flip;
    if (symbol && (top < 0 || __builtin_clz((unsigned)symbol) >
                                  __builtin_clz((unsigned)(top ^ flip))))
      top = order[index];
  }
  Mask digits = 0;
  // The envelope charges one pad and 31 three-character constant names.
  int code = 0, discount = -14;
  for (int index = 0; index < distinct; index++) {
    int symbol = order[index];
    if (symbol == top)
      continue;
    if (code == 0)
      discount += 14 * frequency[symbol];
    else if (code <= 2)
      discount += frequency[symbol];
    digits |= Mask(symbol ^ flip) << (4 * code);
    code++;
  }
  digits |= Mask(top ^ flip) << (4 * code);
  // Decoder lines start at 4. A clear output bit leaves that line free
  // to capture its number. Data cells start after the largest constant, 60.
  Mask hosted = ~(digits << 4) & ~Mask(15);
  Mask required = roots[distinct - 15][polarity_index];
  for (int index = 7; index >= 0; index--) {
    Mask to_build = required & ~hosted;
    unsigned symbol = (to_build >> (8 * index)) & 255;
    required |= parent_union[index][symbol];
  }
  // Close the low-byte dependencies; all larger parents lie in earlier bytes.
  for (int index = 15; index >= 3; index--)
    if ((required & ~hosted) & bit(index))
      required |= parent[index];
  int value = base[distinct - 15][polarity_index] - discount -
              all_build_chars[distinct - 15][polarity_index];
  // One missing mask changes the number of set decoder bits from the mean.
  if (distinct == 15)
    value += (2 - __builtin_popcount((unsigned)(omitted ^ flip))) * 13;
  for (int index = 0; index < 8; index++) {
    value += build_sum[index][((required & ~hosted) >> (8 * index)) & 255] +
             capture_sum[index][((required & hosted) >> (8 * index)) & 255];
  }
  return value;
}

int score() {
  int natural[16], complement[16], count = 0;
  for (int pos = 0; pos < 16; pos++)
    if (frequency[pos])
      natural[count++] = pos;
  std::sort(natural, natural + count, [](int left, int right) {
    return frequency[left] != frequency[right]
               ? frequency[left] > frequency[right]
               : left < right;
  });
  // Complementing reverses numeric tie order within each frequency.
  for (int begin = 0; begin < count;) {
    int end = begin + 1;
    while (end < count && frequency[natural[end]] == frequency[natural[begin]])
      end++;
    for (int pos = begin; pos < end; pos++)
      complement[pos] = natural[end - 1 - (pos - begin)];
    begin = end;
  }
  return std::min(polarity(0, natural), polarity(1, complement));
}

void visit(int symbol, int extra) {
  if (symbol == omitted) {
    visit(symbol + 1, extra);
    return;
  }
  if (symbol == 16) {
    if (extra)
      return;
    int price = score();
    histograms++;
    if (price > best) {
      best = price;
      std::copy(frequency, frequency + 16, winner);
    }
    return;
  }
  int last = omitted == 15 ? 14 : 15;
  for (int copies = symbol == last ? extra : 0; copies <= extra; copies++) {
    frequency[symbol] = 1 + copies;
    visit(symbol + 1, extra - copies);
  }
}

int main(int argc, char **argv) {
  assert(argc == 2);
  read_costs();
  omitted = std::atoi(argv[1]);
  distinct = 16 - (omitted >= 0);
  visit(0, 32 - distinct);
  std::printf("%lld %d", histograms, best);
  for (int count : winner)
    std::printf(" %d", count);
  std::puts("");
}
