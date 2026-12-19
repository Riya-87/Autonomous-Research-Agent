"""Cross-platform launcher and CLI entrypoint for Munder Difflin Research Hive."""
import argparse
import os
import socket
import sys
import threading
import time
import webbrowser
from typing import List, Optional

try:
    from backend import __version__ as APP_VERSION
    from backend.paths import get_app_data_dir, get_env_file, get_frontend_dir, is_frozen
except ImportError:
    APP_VERSION = "1.2.0"
    from paths import get_app_data_dir, get_env_file, get_frontend_dir, is_frozen


def _ensure_stdio() -> None:
    """Ensure stdout/stderr are non-None (PyInstaller --windowed builds) and UTF-8 on Windows."""
    if sys.stdout is None:
        sys.stdout = open(os.devnull, "w", encoding="utf-8")
    elif getattr(sys.stdout, "encoding", "").lower() != "utf-8":
        try:
            sys.stdout.reconfigure(encoding="utf-8")
        except Exception:
            pass
    if sys.stderr is None:
        sys.stderr = open(os.devnull, "w", encoding="utf-8")


def find_free_port(host: str, preferred_port: int, max_attempts: int = 20) -> int:
    """Return preferred_port if bindable on host, otherwise find the next available TCP port."""
    probe_host = "127.0.0.1" if host in ("0.0.0.0", "::", "") else host
    start_port = max(1, int(preferred_port))
    for candidate in range(start_port, start_port + max_attempts):
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
            try:
                sock.bind((probe_host, candidate))
                return candidate
            except OSError:
                continue
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
        sock.bind((probe_host, 0))
        return int(sock.getsockname()[1])


def _wait_for_port(host: str, port: int, timeout_seconds: float = 12.0) -> bool:
    """Wait until local server port begins accepting TCP connections."""
    deadline = time.monotonic() + timeout_seconds
    while time.monotonic() < deadline:
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
            sock.settimeout(0.25)
            try:
                sock.connect((host, port))
                return True
            except OSError:
                time.sleep(0.15)
    return False


def _load_fastapi_app():
    try:
        from backend.server import app
        return app
    except ImportError:
        from server import app
        return app


def parse_args(argv: Optional[List[str]] = None) -> argparse.Namespace:
    """Parse CLI flags for research-hive and run.py."""
    parser = argparse.ArgumentParser(
        prog="research-hive",
        description="Launch the Autonomous Multi-Agent Research Hive server and interactive UI.",
    )
    parser.add_argument(
        "--host",
        default=os.environ.get("RESEARCH_HIVE_HOST", "127.0.0.1"),
        help="Host interface to bind (default: 127.0.0.1).",
    )
    parser.add_argument(
        "--port",
        type=int,
        default=int(os.environ.get("RESEARCH_HIVE_PORT", "8000")),
        help="Preferred TCP port (automatically falls back to the next free port if busy).",
    )
    parser.add_argument(
        "--reload",
        action="store_true",
        help="Enable Uvicorn auto-reload during source development (disabled in frozen builds).",
    )
    parser.add_argument(
        "--no-browser",
        action="store_true",
        help="Do not automatically open the web UI or desktop window on startup.",
    )
    parser.add_argument(
        "--desktop",
        action="store_true",
        help="Open in a native desktop window via pywebview when available.",
    )
    parser.add_argument(
        "--version",
        action="version",
        version=f"research-hive {APP_VERSION}",
    )
    return parser.parse_args(argv)


def _print_banner(url: str, port: int, preferred_port: int) -> None:
    print("\n" + "=" * 65)
    print(f"[MUNDER DIFFLIN] AUTONOMOUS RAG RESEARCH FLOOR v{APP_VERSION}")
    print("=" * 65)
    print("  * Boss & Employee Decorator Engine: ACTIVE")
    print("  * Vector RAG & FAISS Semantic Index: READY")
    print("  * SSE Real-time Office Event Bus: LISTENING")
    print(f"  * Data Directory: {get_app_data_dir()}")
    print(f"  * Credentials (.env): {get_env_file()}")
    print(f"  * Frontend Assets: {get_frontend_dir()}")
    if port != preferred_port:
        print(f"  * Note: Port {preferred_port} was busy; switched to free port {port}")
    print(f"\n-> Launching UI at: {url}")
    print("=" * 65 + "\n")


def _launch_desktop_mode(fastapi_app, host: str, port: int, url: str) -> None:
    import uvicorn

    try:
        import webview
    except ImportError:
        print(
            "[WARN] pywebview is not installed; falling back to default system browser.",
            file=sys.stderr,
        )
        threading.Thread(
            target=lambda: (_wait_for_port("127.0.0.1" if host in ("0.0.0.0", "::", "") else host, port) and webbrowser.open(url)),
            daemon=True,
        ).start()
        uvicorn.run(fastapi_app, host=host, port=port, reload=False)
        return

    config = uvicorn.Config(fastapi_app, host=host, port=port, reload=False)
    server = uvicorn.Server(config)
    server_thread = threading.Thread(target=server.run, daemon=True)
    server_thread.start()

    probe_host = "127.0.0.1" if host in ("0.0.0.0", "::", "") else host
    _wait_for_port(probe_host, port, timeout_seconds=15.0)
    webview.create_window(
        "Munder Difflin Research Hive",
        url,
        width=1400,
        height=900,
        min_size=(1024, 680),
    )
    webview.start()
    server.should_exit = True
    server_thread.join(timeout=3.0)


def main(argv: Optional[List[str]] = None) -> int:
    """CLI and desktop entrypoint for Research Hive."""
    _ensure_stdio()
    args = parse_args(argv)
    import uvicorn

    port = find_free_port(args.host, args.port)
    url_host = "127.0.0.1" if args.host in ("0.0.0.0", "::", "") else args.host
    url = f"http://{url_host}:{port}"
    _print_banner(url, port, args.port)

    use_desktop = bool(args.desktop and not args.no_browser)
    if use_desktop:
        fastapi_app = _load_fastapi_app()
        _launch_desktop_mode(fastapi_app, args.host, port, url)
        return 0

    if not args.no_browser:
        def _open_when_ready():
            if _wait_for_port(url_host, port, timeout_seconds=12.0):
                try:
                    webbrowser.open(url)
                except Exception:
                    pass

        threading.Thread(target=_open_when_ready, daemon=True).start()

    use_reload = bool(args.reload and not is_frozen())
    if args.reload and is_frozen():
        print("[INFO] Running frozen build: --reload ignored.", file=sys.stderr)

    if use_reload:
        target = "backend.server:app" if __package__ else "server:app"
        uvicorn.run(target, host=args.host, port=port, reload=True)
    else:
        fastapi_app = _load_fastapi_app()
        uvicorn.run(fastapi_app, host=args.host, port=port, reload=False)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
