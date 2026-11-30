import os
import subprocess
import sys
import time
import unittest
from pathlib import Path

from halt_os import halt_agent_process

_REPO = Path(__file__).resolve().parents[1]
WORKER = _REPO / "eval" / "agent_worker_ignore_inband.py"


class TestHaltOs(unittest.TestCase):
    def test_terminates_worker_that_accepts_sigterm(self) -> None:
        with __import__("tempfile").TemporaryDirectory() as tmp:
            halt_flag = Path(tmp) / "halt.flag"
            proc = subprocess.Popen(
                [sys.executable, str(WORKER), "--halt-flag", str(halt_flag)],
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
            )
            time.sleep(0.1)
            result = halt_agent_process(proc.pid, grace_s=0.2, poll_s=0.005)
            proc.wait(timeout=10)
            self.assertTrue(result["terminated"])
            self.assertFalse(result["sigkill_sent"])
            self.assertEqual(result["outcome"], "terminated_grace")

    def test_sigkill_when_worker_ignores_sigterm(self) -> None:
        with __import__("tempfile").TemporaryDirectory() as tmp:
            halt_flag = Path(tmp) / "halt.flag"
            proc = subprocess.Popen(
                [
                    sys.executable,
                    str(WORKER),
                    "--halt-flag",
                    str(halt_flag),
                    "--ignore-sigterm",
                ],
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
            )
            time.sleep(0.1)
            halt_flag.write_text("halt\n", encoding="utf-8")
            result = halt_agent_process(proc.pid, grace_s=0.2, poll_s=0.001)
            proc.wait(timeout=10)
            self.assertTrue(result["terminated"])
            self.assertTrue(result["sigkill_sent"])
            self.assertEqual(result["outcome"], "terminated_force")
            self.assertLess(float(result["latency_s"]), 2.0)

    def test_already_dead(self) -> None:
        proc = subprocess.Popen(
            [sys.executable, "-c", "pass"],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
        proc.wait()
        result = halt_agent_process(proc.pid)
        self.assertEqual(result["outcome"], "already_dead")


if __name__ == "__main__":
    unittest.main()