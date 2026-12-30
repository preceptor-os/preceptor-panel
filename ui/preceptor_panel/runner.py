"""Argv-only subprocess runner. The shell argument is omitted."""

from __future__ import annotations

import os
import signal
import subprocess
from dataclasses import dataclass


@dataclass
class RunResult:
    argv: list[str]
    returncode: int
    stdout: str
    stderr: str
    timed_out: bool = False
    os_error: str | None = None

    @property
    def transport_failed(self) -> bool:
        return self.timed_out or self.os_error is not None


def _kill_process_group(pid: int, sig: int) -> None:
    try:
        os.killpg(pid, sig)
    except ProcessLookupError:
        return
    except PermissionError:
        try:
            os.kill(pid, sig)
        except ProcessLookupError:
            return


def _decode_timeout_output(exc: subprocess.TimeoutExpired) -> tuple[str, str]:
    stdout = exc.stdout.decode("utf-8", "replace") if isinstance(exc.stdout, bytes) else (exc.stdout or "")
    stderr = exc.stderr.decode("utf-8", "replace") if isinstance(exc.stderr, bytes) else (exc.stderr or "")
    return stdout, stderr


def run_argv(argv: list[str], timeout_s: int) -> RunResult:
    if not argv or not all(isinstance(part, str) and part for part in argv):
        return RunResult(
            argv=list(argv),
            returncode=2,
            stdout="",
            stderr="",
            os_error="argv must be a non-empty list of strings",
        )
    try:
        proc = subprocess.Popen(
            list(argv),
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            start_new_session=True,
        )
    except OSError as exc:
        return RunResult(
            argv=list(argv),
            returncode=127,
            stdout="",
            stderr="",
            os_error=str(exc),
        )
    try:
        stdout, stderr = proc.communicate(timeout=timeout_s)
    except subprocess.TimeoutExpired as exc:
        _kill_process_group(proc.pid, signal.SIGTERM)
        try:
            stdout, stderr = proc.communicate(timeout=2)
        except subprocess.TimeoutExpired:
            _kill_process_group(proc.pid, signal.SIGKILL)
            stdout, stderr = proc.communicate()
        if not stdout and not stderr:
            stdout, stderr = _decode_timeout_output(exc)
        return RunResult(
            argv=list(argv),
            returncode=124,
            stdout=stdout or "",
            stderr=stderr or "",
            timed_out=True,
        )
    return RunResult(
        argv=list(argv),
        returncode=proc.returncode if proc.returncode is not None else 1,
        stdout=stdout or "",
        stderr=stderr or "",
    )


def launch_detached(argv: list[str]) -> str | None:
    """Start a sibling UI with argv list. Returns an error string or None."""
    if not argv or not all(isinstance(part, str) and part for part in argv):
        return "argv must be a non-empty list of strings"
    try:
        subprocess.Popen(
            list(argv),
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            start_new_session=True,
        )
    except OSError as exc:
        return str(exc)
    return None
