"""
Unit Tests for Autonomous 24/7 Worker Daemon
"""
import unittest
import time
from core import autonomous_worker

class TestAutonomousDaemon(unittest.TestCase):
    def setUp(self):
        self._state_backup = None
        if autonomous_worker.STATE_FILE.exists():
            self._state_backup = autonomous_worker.STATE_FILE.read_text(encoding="utf-8")

    def tearDown(self):
        if self._state_backup is not None:
            autonomous_worker.STATE_FILE.write_text(self._state_backup, encoding="utf-8")

    def test_daemon_instance(self):
        daemon = autonomous_worker.get_daemon()
        self.assertIsNotNone(daemon)

        # Verify initial status structure
        status = daemon.get_status()
        self.assertIn("is_running", status)
        self.assertIn("interval_minutes", status)
        self.assertIn("log_count", status)

    def test_daemon_logging(self):
        daemon = autonomous_worker.get_daemon()
        test_msg = "Test autonomous event entry"
        daemon.log(test_msg)

        logs = daemon.get_logs()
        self.assertTrue(any(test_msg in l for l in logs), "Expected test message in daemon logs")

    def test_cross_process_lock_prevents_overlap(self):
        daemon = autonomous_worker.AutonomousDaemon()
        daemon._release_cross_process_lock()
        self.assertTrue(daemon._acquire_cross_process_lock())
        self.assertFalse(daemon._acquire_cross_process_lock(), "Second lock acquire should fail while active")
        daemon._release_cross_process_lock()
        self.assertTrue(daemon._acquire_cross_process_lock())
        daemon._release_cross_process_lock()

if __name__ == "__main__":
    unittest.main()
