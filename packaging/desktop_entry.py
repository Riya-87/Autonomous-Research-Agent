"""Frozen desktop entrypoint bundled by PyInstaller."""
import importlib.util
import os
import sys

ROOT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT_DIR not in sys.path:
    sys.path.insert(0, ROOT_DIR)

from backend.launcher import main  # noqa: E402


if __name__ == "__main__":
    args = list(sys.argv[1:])
    if (
        "--desktop" not in args
        and "--no-browser" not in args
        and importlib.util.find_spec("webview") is not None
    ):
        args.insert(0, "--desktop")
    raise SystemExit(main(args))
