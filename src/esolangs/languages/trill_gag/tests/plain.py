"""The simplest Trill Gag generator, and the shipped one: it has no other route."""

from esolangs.languages.trill_gag.generator import trill_gag


def plain(table: str) -> str:
    return trill_gag(table)


ROUTES: dict[str, tuple[str, object]] = {}
