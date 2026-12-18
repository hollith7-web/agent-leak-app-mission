"""Cross-platform regression checks for demo, cron and negative evidence."""
import importlib.util
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import demo


def module(name):
    spec = importlib.util.spec_from_file_location(name, Path(__file__).with_name(name + ".py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


class Review(unittest.TestCase):
    def test_health(self):
        check = module("check-monitor").check
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp)
            meta, csv = folder / "run.txt", folder / "monitor.csv"
            meta.write_text("LAUNCHER_PID=1")
            csv.write_text("pid,rss_kib\n")
            self.assertEqual(check(folder, 10)[0], "ERROR")
            csv.write_text("pid,rss_kib\n2,100\n")
            self.assertEqual(check(folder, 10)[0], "OK")
            os.utime(csv, (1, 1))
            self.assertEqual(check(folder, 10)[0], "STALE")
            meta.write_text("OBSERVATION=alive_at_deadline")
            self.assertEqual(check(folder, 10)[0], "FINISHED")
            meta.write_text("MONITOR_ERROR=invalid_capture")
            self.assertEqual(check(folder, 10)[0], "ERROR")

    def test_wrong_failure_reason(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "no-home.log").write_text("[FAIL]\n   >>> Port mismatch\nSystem Boot Failed\nWAIT_STATUS=1\n")
            with self.assertRaisesRegex(ValueError, "no-home"):
                module("verify-evidence").verify_boot(root)

    def test_descendants(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "monitor.csv").write_text("pid,ppid,start_ticks\n1,0,1\n2,1,2\n3,1,3\n4,3,4\n2,1,5\n")
            rows = demo.samples(root, "LAUNCHER_PID=1")
            self.assertEqual([(r["pid"], r["start_ticks"]) for r in rows],
                             [("2","2"), ("3","3"), ("4","4"), ("2","5")])

    def test_retry(self):
        old = Path.cwd()
        with tempfile.TemporaryDirectory() as tmp:
            try:
                os.chdir(tmp)
                with patch.object(demo.sys, "argv", ["demo", "cpu", "--live", __file__, "--retry"]), \
                     patch.object(demo.sys, "platform", "linux"), \
                     patch.object(os, "geteuid", return_value=1000, create=True), \
                     patch.object(os, "access", return_value=True), \
                     patch.object(demo, "present", side_effect=[(False, "miss"), (True, "hit")]) as run:
                    self.assertEqual(demo.main(), 0)
                    first, second = run.call_args_list
                    self.assertEqual(second.args[2], first.args[2] / "retry-cpu")
            finally:
                os.chdir(old)


if __name__ == "__main__":
    unittest.main()
