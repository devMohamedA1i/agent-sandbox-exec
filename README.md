# agent-sandbox-exec

Subprocess runner with environment scrubbing, allowlisted binaries, POSIX resource limits, and timeouts.
A Python package for agentic AI systems and MCP servers that runs locally, with a test suite designed to pass completely offline.

## Problem

Agent tools that shell out inherit the whole environment and can runaway. This runner executes only allowlisted binaries, scrubs env vars, applies CPU/memory/file rlimits, and normalizes timeouts.

## Quickstart

1. Install:

```bash
python -m venv .venv && source .venv/bin/activate
pip install -e ".[dev]"
```

2. Run an allowlisted command:

```bash
agent-sandbox-exec --allow /usr/bin/python3 -- python3 -c "print(2 + 3)"
```

3. Python API:

```python
from agent_sandbox_exec import SandboxExec

runner = SandboxExec(["/usr/bin/python3"])
print(runner.run(["python3", "-c", "print(1)"]).stdout)
```

## Architecture

Validation maps the requested program basename to an allowlisted absolute path. The child environment keeps only allowlisted variables plus explicit extras. `preexec_fn` applies CPU, address-space, and open-file rlimits before exec.

## Usage

CLI flags (`--allow`, `--workdir`, `--timeout`, `--cpu-seconds`, `--memory-mb`, `--json`) must come before `--`; everything after `--` is the command.

## License

Apache-2.0. See [LICENSE](LICENSE).
