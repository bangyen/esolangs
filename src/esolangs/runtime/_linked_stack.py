"""Immutable stacks with shared tails and bottom-first public views."""

from collections.abc import Iterable

type Stack[T] = tuple[T, Stack[T]] | None


def from_values[T](values: Iterable[T], tail: Stack[T] = None) -> Stack[T]:
    for value in values:
        tail = value, tail
    return tail


def values[T](stack: Stack[T]) -> tuple[T, ...]:
    items = []
    while stack is not None:
        value, stack = stack
        items.append(value)
    return tuple(reversed(items))
