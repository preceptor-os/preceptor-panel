"""Confirm gate for mutate argv. Cancel or default No yields zero mutate argv."""

from __future__ import annotations

from collections.abc import Callable, Sequence


def mutate_argv_after_confirm(accepted: bool, argv: Sequence[str]) -> list[str] | None:
    """Return argv only when the operator explicitly accepted. Otherwise no mutate."""
    if accepted is not True:
        return None
    return list(argv)


def gated_mutate_argv(ask_yes: Callable[[], bool], argv: Sequence[str]) -> list[str] | None:
    """Ask first. A No / Cancel / closed dialog never returns mutate argv."""
    accepted = ask_yes() is True
    return mutate_argv_after_confirm(accepted, argv)
