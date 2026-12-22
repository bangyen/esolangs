"""Where each language's resource classes live, and its owned providers."""

from __future__ import annotations

import importlib
import inspect
from collections.abc import Callable
from pathlib import Path

from esolangs.registry import LANGUAGES

PACKAGES = Path(__file__).resolve().parents[2] / "src/esolangs/languages"
COLUMNS = frozenset({"execution", "workspace", "scaling"})


def _provider(language: str, reference: object) -> Callable[..., object]:
    """Resolve only an owned, explicitly named formula provider."""
    if not isinstance(reference, str):
        raise ValueError("resource provider must be a module:function reference")
    module, separator, function = reference.partition(":")
    prefix = f"esolangs.languages.{LANGUAGES[language].id}."
    if not separator or not module.startswith(prefix) or not function.isidentifier():
        raise ValueError("resource provider must belong to its language")
    provider = getattr(importlib.import_module(module), function, None)
    if (
        not inspect.isfunction(provider)
        or provider.__module__ != module
        or provider.__name__ != function
    ):
        raise ValueError("resource provider is not an owned function")
    return provider
