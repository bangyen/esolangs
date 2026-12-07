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
        tables += (_WS_N6, _SIZE_N6)
    if n == 8:
        tables += (_WS_N8,)
    return tables
