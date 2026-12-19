"""Cross-platform path resolution for dev checkouts, pip/pipx installs, Docker, and PyInstaller bundles."""
import os
import sys
from pathlib import Path
from typing import Optional

APP_NAME = "ResearchHive"
LINUX_APP_DIR_NAME = "research-hive"
ENV_OVERRIDE_VAR = "RESEARCH_HIVE_HOME"


def is_frozen() -> bool:
    """Return True when executing inside a frozen bundle (e.g. PyInstaller)."""
    return bool(getattr(sys, "frozen", False))


def get_bundle_root() -> Path:
    """Return the read-only bundle root (sys._MEIPASS when frozen, repository root in dev)."""
    meipass = getattr(sys, "_MEIPASS", None)
    if is_frozen() and meipass:
        return Path(meipass).resolve()
    return Path(__file__).resolve().parent.parent


def is_dev_checkout() -> bool:
    """Return True when running unfrozen directly inside a writable source checkout."""
    if is_frozen():
        return False
    module_path = Path(__file__).resolve()
    if "site-packages" in module_path.parts or "dist-packages" in module_path.parts:
        return False
    root = module_path.parent.parent
    has_markers = (
        (root / "pyproject.toml").is_file()
        or (root / "run.py").is_file()
        or (root / ".git").exists()
    )
    return has_markers and os.access(root, os.W_OK)


def get_os_data_dir(platform_name: Optional[str] = None) -> Path:
    """Return the OS-appropriate per-user writable data directory for Research Hive."""
    plat = platform_name or sys.platform
    if plat.startswith("win") or (platform_name is None and os.name == "nt"):
        base = os.environ.get("APPDATA") or os.environ.get("LOCALAPPDATA")
        root = Path(base).expanduser() if base else (Path.home() / "AppData" / "Roaming")
        return (root / APP_NAME).resolve()
    if plat == "darwin":
        return (Path.home() / "Library" / "Application Support" / APP_NAME).resolve()
    xdg = os.environ.get("XDG_DATA_HOME", "").strip()
    root = Path(xdg).expanduser() if xdg else (Path.home() / ".local" / "share")
    return (root / LINUX_APP_DIR_NAME).resolve()


def get_app_data_dir() -> Path:
    """Return the writable runtime data directory (.json state, persisted config)."""
    override = os.environ.get(ENV_OVERRIDE_VAR, "").strip()
    if override:
        return Path(override).expanduser().resolve()
    if is_dev_checkout():
        return (Path(__file__).resolve().parent.parent / "data").resolve()
    return get_os_data_dir()


def get_env_file() -> Path:
    """Return the writable .env path for storing verified API keys."""
    override = os.environ.get(ENV_OVERRIDE_VAR, "").strip()
    if override:
        return (Path(override).expanduser().resolve() / ".env")
    if is_dev_checkout():
        return (Path(__file__).resolve().parent.parent / ".env").resolve()
    return get_os_data_dir() / ".env"


def get_prefs_file() -> Path:
    """Return the writable JSON preferences path for LLM manager state."""
    return get_app_data_dir() / "llm_preferences.json"


def get_frontend_dir() -> Path:
    """Resolve the frontend static directory across frozen bundles, pip wheels, and dev checkouts."""
    candidates = []
    meipass = getattr(sys, "_MEIPASS", None)
    if is_frozen() and meipass:
        candidates.append(Path(meipass) / "frontend")
        candidates.append(Path(meipass) / "backend" / "frontend")
    pkg_dir = Path(__file__).resolve().parent
    candidates.append(pkg_dir / "frontend")
    candidates.append(pkg_dir.parent / "frontend")
    for candidate in candidates:
        resolved = candidate.resolve()
        if resolved.is_dir() and (resolved / "index.html").is_file():
            return resolved
    return candidates[-1].resolve()
