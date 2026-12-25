"""Table semantics through the public source-binding path."""

from esolangs.languages.trml import generator


def test_names_are_distinct_visible_characters() -> None:
    assert len(set(generator._NAMES)) == len(generator._NAMES)
    assert all(name.isprintable() and not name.isspace() for name in generator._NAMES)
