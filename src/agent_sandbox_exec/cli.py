"""CLI for agent-sandbox-exec."""

from __future__ import annotations

import argparse
import json
import sys

from . import __version__
from .core import SandboxExec


def build_parser():
    p = argparse.ArgumentParser(
        prog="agent-sandbox-exec",
        description="Run allowlisted commands with scrubbed environment and limits.",
    )
    p.add_argument("command", nargs="*", default=[], help="command to run after --")
    p.add_argument("--allow", action="append", default=[], help="allowed binary path (repeatable)")
    p.add_argument("--workdir", default=".")
    p.add_argument("--timeout", type=float, default=10.0)
    p.add_argument("--cpu-seconds", type=int, default=5)
    p.add_argument("--memory-mb", type=int, default=1024)
    p.add_argument("--json", action="store_true")
    p.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    return p


def main(argv=None):
    # Support the conventional `--` separator: options before it, command after.
    argv = list(argv or sys.argv[1:])
    command = []
    if "--" in argv:
        index = argv.index("--")
        command = argv[index + 1 :]
        argv = argv[:index]
    args = build_parser().parse_args(argv)
    if command:
        args.command = command
    try:
        allowed = args.allow or ["/bin/echo", "/usr/bin/python3", "python3"]
        runner = SandboxExec(
            allowed,
            workdir=args.workdir,
            timeout=args.timeout,
            cpu_seconds=args.cpu_seconds,
            memory_mb=args.memory_mb,
        )
        result = runner.run(args.command)
        if args.json:
            print(json.dumps(result.to_dict(), indent=2))
        else:
            sys.stdout.write(result.stdout)
            sys.stderr.write(result.stderr)
        return result.exit_code
    except Exception as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
