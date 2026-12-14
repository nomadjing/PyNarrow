import subprocess
import sys
from importlib.metadata import version


def test_cli_version() -> None:
    result = subprocess.run(
        [sys.executable, "-m", "pynarrow", "--version"],
        capture_output=True,
        text=True,
        check=True,
    )
    assert result.stdout.strip() == f"pynarrow {version('pynarrow')}"
