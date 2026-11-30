"""Quick dispatch trigger for immediate job application run."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import config
from core import db, autonomous_worker

# Check queue
leads = db.get_uncontacted_partners_with_emails(limit=100)
stats = db.get_stats_summary()

print(f"=== TODAY'S DISPATCH STATUS ===")
print(f"Today sent: {stats['today_sent']} / {stats['daily_limit']}")
print(f"Daily remaining quota: {stats['daily_remaining']}")
print(f"Leads available today: {len(leads)}")
if leads:
    print("\nTop 10 targets:")
    for l in leads[:10]:
        print(f"  {l['company_name']} ({l['country']}) -> {l['contact_email']}")

print(f"\n--- TRIGGERING AUTONOMOUS CYCLE ---")
daemon = autonomous_worker.get_daemon()
daemon._cycle_running = False
daemon._target_region = "all"
daemon._execute_cycle()

print("\n=== POST-CYCLE SUMMARY ===")
stats2 = db.get_stats_summary()
print(f"Today sent after cycle: {stats2['today_sent']} / {stats2['daily_limit']}")
apps = db.get_recent_applications(limit=8)
print("Recent applications:")
for a in apps:
    print(f"  {a['sent_at']} | {a['company_name']} -> {a['recipient_email']} [{a['status']}]")
