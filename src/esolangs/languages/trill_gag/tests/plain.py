"""The simplest Trill Gag generator: every table ranked, none indexed by its count."""

from esolangs.languages.trill_gag import generator


def plain(table: str) -> str:
    return generator._built(table, counted=False).source


ROUTES: dict[str, tuple[str, object]] = {
    "popcount tables": ("_by_count", False),
}
