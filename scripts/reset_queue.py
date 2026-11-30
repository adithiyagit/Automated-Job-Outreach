"""
Reset applied partners back to email_found for a fresh day of outreach.
Only resets partners that have verified email and were previously applied to.
"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import sqlite3

DB_PATH = Path(__file__).resolve().parent.parent / "data" / "automation.db"
conn = sqlite3.connect(str(DB_PATH))
cur = conn.cursor()

# Count before
cur.execute("SELECT COUNT(*) FROM partners WHERE status = 'applied' AND email_status = 'verified'")
before = cur.fetchone()[0]
print(f"Partners with status=applied & email_status=verified: {before}")

# Reset them so the engine can dispatch again today
cur.execute("""
    UPDATE partners 
    SET status = 'email_found'
    WHERE status = 'applied' 
    AND email_status = 'verified'
    AND contact_email IS NOT NULL 
    AND contact_email != ''
""")
reset_count = cur.rowcount
conn.commit()

# Count after
cur.execute("SELECT COUNT(*) FROM partners WHERE status = 'email_found' AND email_status = 'verified'")
ready = cur.fetchone()[0]
print(f"Reset {reset_count} partners -> now {ready} verified leads in queue")

conn.close()
print("Queue reset complete!")
