"""
Standalone 24/7 Autonomous Job Outreach Runner
Runs continuously in the background independent of whether a browser tab is open,
monitoring Gmail bounces, discovering new verified companies & live job openings,
and dispatching tailored applications every scan interval up to the daily quota.
"""
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from core import db, autonomous_worker

def main():
    db.init_db()
    daemon = autonomous_worker.AutonomousDaemon()
    interval = getattr(daemon, "_interval_minutes", 15) or 15
    region = getattr(daemon, "_target_region", "all") or "all"
    daemon.start(interval_minutes=interval, target_region=region)

    print(f"24/7 Standalone Autopilot active (Interval: {interval}m | Region: {region})", flush=True)
    try:
        while True:
            if not daemon.is_local_thread_running():
                # Respect explicit Pause from dashboard unless re-enabled
                daemon._load_state()
                if daemon._is_enabled:
                    daemon.start(interval_minutes=daemon._interval_minutes, target_region=daemon._target_region)
            time.sleep(15)
    except KeyboardInterrupt:
        daemon.stop()

if __name__ == "__main__":
    main()
