"""Single-command orchestrator: discover -> download -> process."""

import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).parent
PYTHON = sys.executable

STEPS = [
    HERE / "discover.py",
    HERE / "download.py",
    HERE / "process.py",
]


def main():
    for script in STEPS:
        result = subprocess.run([PYTHON, str(script)])
        if result.returncode != 0:
            sys.exit(result.returncode)


if __name__ == "__main__":
    main()
