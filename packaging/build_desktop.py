"""Cross-platform PyInstaller build driver for Autonomous Research Hive."""
import argparse
import importlib.util
import os
import subprocess
import sys
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent


def build(mode: str = "onedir", windowed: bool = False, name: str = "ResearchHive") -> Path:
    """Invoke PyInstaller with bundle data, hidden imports, and platform options."""
    if importlib.util.find_spec("PyInstaller") is None:
        raise RuntimeError("PyInstaller is not installed. Run: pip install '.[packaging]'")

    entry = ROOT_DIR / "packaging" / "desktop_entry.py"
    frontend_dir = ROOT_DIR / "frontend"
    build_dir = ROOT_DIR / "build" / "pyinstaller"
    dist_dir = ROOT_DIR / "dist"
    build_dir.mkdir(parents=True, exist_ok=True)
    dist_dir.mkdir(parents=True, exist_ok=True)

    cmd = [
        sys.executable,
        "-m",
        "PyInstaller",
        "--noconfirm",
        "--clean",
        "--name",
        name,
        "--specpath",
        str(build_dir),
        "--workpath",
        str(build_dir / "work"),
        "--distpath",
        str(dist_dir),
        f"--{mode}",
        "--add-data",
        f"{frontend_dir}{os.pathsep}frontend",
        "--paths",
        str(ROOT_DIR),
        "--paths",
        str(ROOT_DIR / "backend"),
        "--collect-submodules",
        "backend",
        "--collect-submodules",
        "uvicorn",
        "--collect-data",
        "webview",
        "--hidden-import",
        "faiss",
        "--hidden-import",
        "rank_bm25",
        "--hidden-import",
        "httpx",
        "--hidden-import",
        "dotenv",
    ]

    if windowed:
        cmd.append("--windowed")
        if sys.platform == "darwin":
            cmd.extend(["--osx-bundle-identifier", "io.github.codexboy0417.researchhive"])

    cmd.append(str(entry))

    print("Running PyInstaller:", " ".join(cmd))
    subprocess.run(cmd, cwd=str(ROOT_DIR), check=True)
    return dist_dir


def main() -> int:
    parser = argparse.ArgumentParser(description="Build standalone Research Hive desktop executable.")
    parser.add_argument(
        "--mode",
        choices=("onedir", "onefile"),
        default="onedir",
        help="PyInstaller bundle layout (default: onedir).",
    )
    parser.add_argument(
        "--windowed",
        action="store_true",
        help="Hide terminal window (recommended with pywebview on Windows/macOS).",
    )
    parser.add_argument(
        "--name",
        default="ResearchHive",
        help="Output application bundle/binary name (default: ResearchHive).",
    )
    args = parser.parse_args()
    out_dir = build(mode=args.mode, windowed=args.windowed, name=args.name)
    print(f"Build completed under: {out_dir}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
