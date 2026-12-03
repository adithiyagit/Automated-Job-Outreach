import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import sqlite3
from core import db
from scrapers import odoo_partners, job_boards

# 1. Clean up duplicate 'Domain already contacted' daemon loop spam rows
conn = sqlite3.connect(str(db.config.DATABASE_PATH))
cur = conn.cursor()
cur.execute("DELETE FROM applications WHERE status = 'skipped' AND error_message = 'Domain already contacted'")
deleted_spam = cur.rowcount
conn.commit()
conn.close()
print(f"Cleaned {deleted_spam} duplicate daemon-skip spam rows.")

# 2. Seed new MX-verified global/India/Kerala/BLR/HYD partners
p_stats = odoo_partners.sync_verified_partners_to_db(enrich_emails=True)
print("Partner sync:", p_stats)

# 3. Crawl Infopark & live job feeds
j_stats = job_boards.sync_all_fresh_jobs(max_enrich=12)
print("Live job sync:", j_stats)

# 4. Verify uncontacted counts per hub
stats = db.get_stats_summary()
print("\n=== UPDATED QUEUE STATS ===")
print("Uncontacted ready in queue:", stats["uncontacted_count"])
print("Bangalore ready:", len(db.get_uncontacted_partners_with_emails(50, "bangalore")))
print("Hyderabad ready:", len(db.get_uncontacted_partners_with_emails(50, "hyderabad")))
print("Kerala ready:", len(db.get_uncontacted_partners_with_emails(50, "kerala")))
for lead in db.get_uncontacted_partners_with_emails(35, "all"):
    print(f"  -> {lead['company_name']} ({lead['country']} / {lead.get('city','')}) | {lead['contact_email']} | {lead['partner_tier']}")
