"""Normalize emitted text and raster source for development checks."""

from esolangs.compressed import CompressedText
from esolangs.raster import Raster


def source_units(program: object) -> int:
    """Return characters for text, pixels for raster source."""
    if isinstance(program, CompressedText):
        return len(program)
    if isinstance(program, Raster):
        # Rasters are rectangular; dimensions avoids building the RGB view.
        width, height = program.dimensions
        return width * height
    return len(str(program))
