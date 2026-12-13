import sys

import pytest

from agent_sandbox_exec import SandboxExec
from agent_sandbox_exec.cli import main


def test_allowlist_and_env_scrub(monkeypatch):
    monkeypatch.setenv("SECRET_TOKEN", "nope")
    runner = SandboxExec([sys.executable], env_allowlist=("PATH",))
    assert "SECRET_TOKEN" not in runner.scrub_env()
    with pytest.raises(ValueError):
        runner.validate_command(["rm", "-rf", "/"])


def test_run_python(tmp_path):
    runner = SandboxExec([sys.executable], workdir=tmp_path)
    result = runner.run([sys.executable, "-c", "print(2 + 3)"])
    assert result.exit_code == 0
    assert result.stdout.strip() == "5"


def test_timeout(tmp_path):
    runner = SandboxExec([sys.executable], workdir=tmp_path, timeout=0.2)
    result = runner.run([sys.executable, "-c", "import time; time.sleep(5)"])
    assert result.timed_out is True
    assert result.exit_code == 124


def test_cli_json(tmp_path, capsys):
    code = main(
        [
            "--allow",
            sys.executable,
            "--json",
            "--workdir",
            str(tmp_path),
            "--",
            sys.executable,
            "-c",
            "print('ok')",
        ]
    )
    assert code == 0
    assert '"stdout": "ok\\n"' in capsys.readouterr().out
