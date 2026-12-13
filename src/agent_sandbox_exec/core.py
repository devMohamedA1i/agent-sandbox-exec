"""Allowlisted subprocess execution with scrubbed env and rlimits."""

from __future__ import annotations

import contextlib
import os
import resource
import subprocess
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True, slots=True)
class ExecResult:
    exit_code: int
    stdout: str
    stderr: str
    timed_out: bool = False
    command: tuple[str, ...] = ()

    def to_dict(self):
        return {
            "exit_code": self.exit_code,
            "stdout": self.stdout,
            "stderr": self.stderr,
            "timed_out": self.timed_out,
            "command": list(self.command),
        }


def _limits(cpu_seconds, memory_mb, max_files):
    def apply():
        # Some platforms (notably macOS) reject finite RLIMIT_AS values in
        # setrlimit; apply each limit best-effort so exec never fails here.
        limits = []
        if cpu_seconds:
            limits.append((resource.RLIMIT_CPU, int(cpu_seconds)))
        if memory_mb:
            limits.append((resource.RLIMIT_AS, int(memory_mb) * 1024 * 1024))
        if max_files:
            limits.append((resource.RLIMIT_NOFILE, int(max_files)))
        for limit_resource, value in limits:
            with contextlib.suppress(ValueError, OSError):
                resource.setrlimit(limit_resource, (value, value))

    return apply


class SandboxExec:
    def __init__(
        self,
        allowed_binaries,
        workdir=".",
        timeout=10.0,
        cpu_seconds=5,
        memory_mb=1024,
        max_files=256,
        env_allowlist=("PATH", "LANG", "LC_ALL"),
        extra_env=None,
    ):
        self.allowed = {Path(b).name: b for b in allowed_binaries}
        self.workdir = Path(workdir).resolve()
        self.timeout = float(timeout)
        self.cpu_seconds = cpu_seconds
        self.memory_mb = memory_mb
        self.max_files = max_files
        self.env_allowlist = tuple(env_allowlist)
        self.extra_env = dict(extra_env or {})

    def scrub_env(self):
        env = {k: os.environ[k] for k in self.env_allowlist if k in os.environ}
        env.update(self.extra_env)
        return env

    def validate_command(self, argv):
        if not argv:
            raise ValueError("command is empty")
        program = Path(str(argv[0])).name
        if program not in self.allowed:
            raise ValueError(f"binary not allowlisted: {argv[0]}")
        return [self.allowed[program], *[str(a) for a in argv[1:]]]

    def run(self, argv, input_text=None):
        command = self.validate_command(argv)
        try:
            result = subprocess.run(
                command,
                cwd=str(self.workdir),
                env=self.scrub_env(),
                input=input_text,
                capture_output=True,
                text=True,
                timeout=self.timeout,
                preexec_fn=_limits(self.cpu_seconds, self.memory_mb, self.max_files),
                check=False,
            )
            return ExecResult(
                result.returncode, result.stdout, result.stderr, False, tuple(command)
            )
        except subprocess.TimeoutExpired as exc:
            return ExecResult(124, exc.stdout or "", exc.stderr or "timeout", True, tuple(command))
