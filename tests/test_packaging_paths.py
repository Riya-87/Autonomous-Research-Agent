"""Unit tests for installable path resolution, dynamic port fallback, and CLI launcher."""
import os
import socket
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from backend import launcher, llm_manager, paths


class TestPackagingPaths(unittest.TestCase):
    def setUp(self):
        self._orig_env = dict(os.environ)

    def tearDown(self):
        os.environ.clear()
        os.environ.update(self._orig_env)

    def test_dev_checkout_paths_default(self):
        os.environ.pop(paths.ENV_OVERRIDE_VAR, None)
        self.assertFalse(paths.is_frozen())
        self.assertTrue(paths.is_dev_checkout())
        self.assertEqual(paths.get_env_file().name, ".env")
        self.assertEqual(paths.get_prefs_file().name, "llm_preferences.json")
        self.assertEqual(paths.get_prefs_file().parent.name, "data")
        frontend = paths.get_frontend_dir()
        self.assertTrue((frontend / "index.html").is_file())

    def test_research_hive_home_override_and_persistence(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            os.environ[paths.ENV_OVERRIDE_VAR] = tmpdir
            expected_home = Path(tmpdir).resolve()
            self.assertEqual(paths.get_app_data_dir(), expected_home)
            self.assertEqual(paths.get_env_file(), expected_home / ".env")
            self.assertEqual(paths.get_prefs_file(), expected_home / "llm_preferences.json")

            nested_home = expected_home / "nested_user_data"
            os.environ[paths.ENV_OVERRIDE_VAR] = str(nested_home)
            llm_manager._upsert_env_var("OPENROUTER_API_KEY", "or-test-key-9876")
            self.assertTrue((nested_home / ".env").is_file())
            loaded_env = llm_manager._read_env_dict()
            self.assertEqual(loaded_env.get("OPENROUTER_API_KEY"), "or-test-key-9876")

            llm_manager._remove_env_var("OPENROUTER_API_KEY")
            self.assertNotIn("OPENROUTER_API_KEY", os.environ)
            self.assertNotIn("OPENROUTER_API_KEY", llm_manager._read_env_dict())

    def test_frozen_meipass_resolution(self):
        os.environ.pop(paths.ENV_OVERRIDE_VAR, None)
        with tempfile.TemporaryDirectory() as tmpdir:
            meipass = Path(tmpdir) / "_MEIbundle"
            bundled_frontend = meipass / "frontend"
            bundled_frontend.mkdir(parents=True)
            (bundled_frontend / "index.html").write_text("<html></html>", encoding="utf-8")

            with mock.patch.object(sys, "frozen", True, create=True), mock.patch.object(
                sys, "_MEIPASS", str(meipass), create=True
            ):
                self.assertTrue(paths.is_frozen())
                self.assertFalse(paths.is_dev_checkout())
                self.assertEqual(paths.get_bundle_root(), meipass.resolve())
                self.assertEqual(paths.get_frontend_dir(), bundled_frontend.resolve())
                # Writable user config must stay outside the read-only bundle root
                self.assertNotEqual(paths.get_env_file().parent, meipass.resolve())
                self.assertNotEqual(paths.get_prefs_file().parent, meipass.resolve())

    def test_os_data_dirs_across_platforms(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            os.environ["APPDATA"] = tmpdir
            self.assertEqual(
                paths.get_os_data_dir("win32"),
                (Path(tmpdir) / paths.APP_NAME).resolve(),
            )
            mac_dir = paths.get_os_data_dir("darwin")
            self.assertEqual(mac_dir.name, paths.APP_NAME)
            self.assertIn("Application Support", mac_dir.parts)

            os.environ["XDG_DATA_HOME"] = tmpdir
            self.assertEqual(
                paths.get_os_data_dir("linux"),
                (Path(tmpdir) / paths.LINUX_APP_DIR_NAME).resolve(),
            )

    def test_find_free_port_skips_occupied(self):
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as occupied:
            occupied.bind(("127.0.0.1", 0))
            busy_port = occupied.getsockname()[1]
            chosen = launcher.find_free_port("127.0.0.1", busy_port, max_attempts=15)
            self.assertNotEqual(chosen, busy_port)
            self.assertGreater(chosen, 0)

    def test_launcher_parse_args(self):
        defaults = launcher.parse_args([])
        self.assertEqual(defaults.host, "127.0.0.1")
        self.assertEqual(defaults.port, 8000)
        self.assertFalse(defaults.reload)
        self.assertFalse(defaults.desktop)
        self.assertFalse(defaults.no_browser)

        custom = launcher.parse_args(["--host", "0.0.0.0", "--port", "9015", "--desktop", "--no-browser"])
        self.assertEqual(custom.host, "0.0.0.0")
        self.assertEqual(custom.port, 9015)
        self.assertTrue(custom.desktop)
        self.assertTrue(custom.no_browser)

    def test_server_frontend_dir_exists(self):
        from backend import server

        self.assertTrue(os.path.isdir(server.FRONTEND_DIR))
        self.assertTrue(os.path.isfile(os.path.join(server.FRONTEND_DIR, "index.html")))

    def test_build_desktop_includes_scriptname_and_frontend_data(self):
        import importlib.util

        script_path = Path(__file__).resolve().parent.parent / "packaging" / "build_desktop.py"
        spec = importlib.util.spec_from_file_location("rh_build_desktop", script_path)
        build_desktop = importlib.util.module_from_spec(spec)
        assert spec.loader is not None
        spec.loader.exec_module(build_desktop)

        with mock.patch("importlib.util.find_spec", return_value=object()), mock.patch.object(
            build_desktop.subprocess, "run"
        ) as mock_run:
            build_desktop.build(mode="onedir", windowed=True, name="ResearchHive")

        mock_run.assert_called_once()
        cmd = mock_run.call_args[0][0]
        self.assertTrue(cmd[-1].endswith(os.path.join("packaging", "desktop_entry.py")))
        self.assertIn("--windowed", cmd)
        self.assertTrue(any(arg.endswith(f"{os.pathsep}frontend") for arg in cmd))


if __name__ == "__main__":
    unittest.main()
