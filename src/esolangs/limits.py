"""Explicit execution and whole-invocation budgets."""

from dataclasses import dataclass

from esolangs.runtime._validate import check_memory_size, check_timeout, check_whole


@dataclass(frozen=True, slots=True, kw_only=True)
class ExecutionLimits:
    """Deadlines and resource caps for a program invocation.

    Args:
        preparation_timeout: Seconds for acquisition, worker startup, and
            source preparation. Selects isolation when source needs preparing.
        execution_timeout: Seconds for acquisition and for execution, each
            with its own budget. Worker startup uses the total and preparation
            deadlines. Selects isolation.
        total_timeout: Seconds for the whole invocation, including acquisition,
            worker startup, preparation, and execution. Selects isolation.
        max_steps: Maximum commands, checked cooperatively.
        max_output: Maximum output in Unicode characters. Selects isolation.
        max_memory: Worker address-space cap in bytes. Linux only.
            Selects isolation.

    An isolated invocation without ``total_timeout`` gets 30 seconds plus any
    ``execution_timeout``.
    """

    preparation_timeout: float | None = None
    execution_timeout: float | None = None
    total_timeout: float | None = None
    max_steps: int | None = None
    max_output: int | None = None
    max_memory: int | None = None

    def __repr__(self) -> str:
        """Render bounds even beyond the decimal integer limit."""
        from esolangs.runtime.memory import repr_value

        return (
            f"{type(self).__qualname__}("
            f"preparation_timeout={self.preparation_timeout!r}, "
            f"execution_timeout={self.execution_timeout!r}, "
            f"total_timeout={self.total_timeout!r}, "
            f"max_steps={repr_value(self.max_steps)}, "
            f"max_output={repr_value(self.max_output)}, "
            f"max_memory={repr_value(self.max_memory)})"
        )

    def __post_init__(self) -> None:
        """Refuse invalid budgets before acquiring source or input."""
        for name in ("preparation_timeout", "execution_timeout", "total_timeout"):
            value = getattr(self, name)
            if value is not None:
                object.__setattr__(self, name, check_timeout(value, name))
        for name in ("max_steps", "max_output"):
            value = getattr(self, name)
            if value is not None:
                object.__setattr__(self, name, check_whole(value, name))
        memory = self.max_memory
        if memory is not None:
            object.__setattr__(self, "max_memory", check_memory_size(memory))
