"""
Munder Difflin Research Hive — Launch Script
Runs FastAPI server and serves the interactive visual office.
"""
import os
import sys

# Ensure repo root is importable when invoked as `python run.py`
ROOT_DIR = os.path.dirname(os.path.abspath(__file__))
if ROOT_DIR not in sys.path:
    sys.path.insert(0, ROOT_DIR)

from backend.launcher import main  # noqa: E402
from backend.paths import is_frozen  # noqa: E402


if __name__ == "__main__":
    cli_args = list(sys.argv[1:])
    if not is_frozen() and "--reload" not in cli_args and "--desktop" not in cli_args:
        cli_args = ["--reload", *cli_args]
    raise SystemExit(main(cli_args))
