"""2.x records with dialect settings: null, missing or empty loads; choices refused."""

import json

import pytest

import esolangs
from esolangs import serialization
from esolangs.raster._png_metadata import read_metadata, write_metadata

REMOVED = "dialect settings were removed in 3.0.0"


def _document(settings: object, *, keep: bool = True) -> str:
    document = json.loads(
        serialization.to_json("Brainfuck", esolangs.generate("Brainfuck", "01"))
    )
    # Written null for 2.x readers.
    assert document["settings"] is None
    if keep:
        document["settings"] = settings
    else:
        del document["settings"]
    return json.dumps(document)


@pytest.mark.parametrize(
    ("settings", "keep"), [(None, True), ({}, True), (None, False)]
)
def test_json_without_choices_loads(settings, keep):
    restored = serialization.from_json("Brainfuck", _document(settings, keep=keep))
    assert restored == esolangs.generate("Brainfuck", "01")


def test_json_with_choices_is_refused():
    with pytest.raises(esolangs.EsolangError, match=REMOVED):
        serialization.from_json("Brainfuck", _document({"cell_bits": 8}))


def _png(tmp_path, settings: object, *, keep: bool = True):
    pytest.importorskip("PIL")
    path = tmp_path / "program.png"
    serialization.to_file("Piet", esolangs.generate("Piet", "01"), path)
    metadata = read_metadata(path.read_bytes())
    assert metadata is not None
    assert metadata["settings"] is None
    if keep:
        metadata["settings"] = settings
    else:
        del metadata["settings"]
    untagged = esolangs.generate("Piet", "01").source.to_png()
    assert read_metadata(untagged) is None
    path.write_bytes(write_metadata(untagged, metadata))
    return path


@pytest.mark.parametrize(("settings", "keep"), [(None, True), (None, False)])
def test_png_without_choices_loads(tmp_path, settings, keep):
    path = _png(tmp_path, settings, keep=keep)
    restored = serialization.from_file("Piet", path)
    assert restored.source == esolangs.generate("Piet", "01").source


def test_png_with_choices_is_refused(tmp_path):
    path = _png(tmp_path, {"codel_size": 2})
    with pytest.raises(esolangs.EsolangError, match=REMOVED):
        serialization.from_file("Piet", path)


def test_program_pickle_without_choices_loads():
    artifact = esolangs.generate("Brainfuck", "01")
    for settings in (None, {}):
        clone = object.__new__(esolangs.ProgramArtifact)
        state = artifact.__getstate__()
        clone.__setstate__([*state[:2], settings, *state[2:]])
        assert clone == artifact


def test_program_pickle_with_choices_is_refused():
    artifact = esolangs.generate("Brainfuck", "01")
    clone = object.__new__(esolangs.ProgramArtifact)
    state = artifact.__getstate__()
    with pytest.raises(ValueError, match=REMOVED):
        clone.__setstate__([*state[:2], {"cell_bits": 8}, *state[2:]])


def test_template_pickle_settings_key():
    template = esolangs.generate("Bitdeque", "0110")
    assert isinstance(template, esolangs.TemplateArtifact)
    clone = object.__new__(esolangs.TemplateArtifact)
    clone.__setstate__({**template.__getstate__(), "settings": None})
    assert clone == template
    refused = object.__new__(esolangs.TemplateArtifact)
    with pytest.raises(ValueError, match=REMOVED):
        refused.__setstate__({**template.__getstate__(), "settings": {"x": 1}})
