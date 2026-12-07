"""Named witnesses for the generated resource bounds."""

from tests.proofs._witness_builders import _diagram_witness
from tests.proofs._witnesses import _morse, _one_i_swapped

# n=6: hunt-best workspace 217 (formula 219) and hunt-best size 257
# (formula 282), both found by random search over the generator in
# December 2026. The workspace table's program is 230 chars; the size
# table's tree is 257 chars and ships as the tree.
_WS_N6 = "0110100111001010011011000110100101011100001000000010101111011100"
_SIZE_N6 = "1110011010101001011011000111100101101100100101100100111001100100"

# n=8: hunt-best workspace 335 (formula 343); program 852 chars.
_WS_N8 = (
    "1001111110001011110001001100000100111101011010000001110110110000101000110111010100010110011010010100100100000111111001011010110100001101010011000101111010001110110010110011110011001110010100111000101111000111000011110001011001011110101011101100011010100101"
)

# Maximal-tree workspace attainers (round 6): the old formula overcounted
# by one bit from n=6 on (the depth-3 zero offset never reaches n+3 bits),
# so the corrected formula is one lower and these trees attain it.
# n=6: tree 282 chars (the scaling ceiling), workspace 218.
_WSMAX_N6 = "1001011001110110011101101001011010010111011010011001011001101001"
# n=7: tree 570 chars (the scaling ceiling), workspace 278.
_WSMAX_N7 = (
    "0110100101111001011010011001011010010110011001110110011110010111011110010110"
    "0111100101110110011110010111011110011001011001110110"
)
# n=8: tree 1143 chars, workspace 342.
_WSMAX_N8 = (
    "0111100101100111011010010111100101111001011010010110011110010110011001111001"
    "0110100101100110011110010111011010011001011101110110011001110111100101110110"
    "1001011101111001011001110111100101110110100101110110100101101001100101111001"
    "0110011110011010011001100111"
)


def resource_tables(n: int) -> tuple[str, ...]:
    """Return additional truth tables for the resource ledger."""
    if n < 2:
        return ()
    tables = (
        _morse("1000", "0010", n),
        _one_i_swapped(n),
        *_diagram_witness("one_i", n, top=27, bottom=2),
        *_diagram_witness("one_i", n, top=27, name="workspace_witness", bottom=2),
    )
    if n == 6:
        tables += (_WS_N6, _SIZE_N6, _WSMAX_N6)
    if n == 7:
        tables += (_WSMAX_N7,)
    if n == 8:
        tables += (_WS_N8, _WSMAX_N8)
    return tables
