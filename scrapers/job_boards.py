"""
Multi-Source Fresh Job Openings Aggregator & Live Crawler
Monitors fresh job openings for Odoo Functional Consultant & Junior Project Manager roles
across Infopark Kochi, RemoteOK, Remotive, Arbeitnow, Jobicy, and global career feeds.
Extracts recruiter/HR emails and verifies MX records before saving.
"""
import requests
from bs4 import BeautifulSoup
from typing import List, Dict, Any, Optional
from datetime import datetime
from core import db, email_finder, email_verifier

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"
    ),
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8"
}

TARGET_KEYWORDS = [
    "odoo", "erp", "business analyst", "project manager",
    "product manager", "project coordinator", "functional consultant",
    "implementation specialist", "scrum master", "qa analyst", "uat"
]

def is_relevant_job(title: str, description: str) -> bool:
    """Checks if a job title or description matches Adithiya's target roles."""
    comb = f"{title} {description}".lower()
    return any(k in comb for k in TARGET_KEYWORDS)

def fetch_remoteok_jobs() -> List[Dict[str, Any]]:
    """Crawls RemoteOK API for fresh ERP & Odoo positions."""
    results = []
    for tag in ["odoo", "erp"]:
        url = f"https://remoteok.com/api?tag={tag}"
        try:
            resp = requests.get(url, headers=HEADERS, timeout=8)
            if resp.status_code == 200:
                data = resp.json()
                for item in data[1:]: # Skip legal disclaimer item
                    pos = item.get("position", "")
                    desc = item.get("description", "")
                    if is_relevant_job(pos, desc):
                        results.append({
                            "job_title": pos,
                            "company_name": item.get("company", ""),
                            "country": item.get("location", "Remote Global"),
                            "website": item.get("company_url", ""),
                            "apply_url": item.get("apply_url", item.get("url", "")),
                            "description": desc[:600],
                            "source": "RemoteOK"
                        })
        except Exception as e:
            print(f"RemoteOK fetch note: {e}")
    return results

def fetch_remotive_jobs() -> List[Dict[str, Any]]:
    """Crawls Remotive API for fresh ERP & Project Manager listings."""
    results = []
    for q in ["odoo", "erp", "project manager"]:
        url = f"https://remotive.com/api/remote-jobs?search={q}"
        try:
            resp = requests.get(url, headers=HEADERS, timeout=8)
            if resp.status_code == 200:
                jobs = resp.json().get("jobs", [])
                for item in jobs:
                    title = item.get("title", "")
                    desc = item.get("description", "")
                    if is_relevant_job(title, desc):
                        results.append({
                            "job_title": title,
                            "company_name": item.get("company_name", ""),
                            "country": item.get("candidate_required_location", "Remote Global"),
                            "website": item.get("url", ""),
                            "apply_url": item.get("url", ""),
                            "description": desc[:600],
                            "source": "Remotive"
                        })
        except Exception as e:
            print(f"Remotive fetch note: {e}")
    return results

def fetch_jobicy_jobs() -> List[Dict[str, Any]]:
    """Crawls Jobicy API for global remote positions."""
    results = []
    url = "https://jobicy.com/api/v2/remote-jobs?count=25&tag=management"
    try:
        resp = requests.get(url, headers=HEADERS, timeout=8)
        if resp.status_code == 200:
            jobs = resp.json().get("jobs", [])
            for item in jobs:
                title = item.get("jobTitle", "")
                desc = item.get("jobDescription", "")
                if is_relevant_job(title, desc):
                    results.append({
                        "job_title": title,
                        "company_name": item.get("companyName", ""),
                        "country": item.get("jobGeo", "Global"),
                        "website": item.get("url", ""),
                        "apply_url": item.get("url", ""),
                        "description": desc[:600],
                        "source": "Jobicy"
                    })
    except Exception as e:
        print(f"Jobicy fetch note: {e}")
    return results

def fetch_infopark_jobs(max_detail_fetch: int = 12) -> List[Dict[str, Any]]:
    """
    Crawls official Infopark Kochi live job portal (infopark.in/companies-job)
    for matching ERP/Odoo/BA/PM/QA roles and extracts verified company HR emails.
    """
    results = []
    url = "https://infopark.in/companies-job"
    role_kws = [
        "odoo", "erp", "business analyst", "project manager",
        "product manager", "project coordinator", "functional consultant",
        "implementation", "scrum", "qa ", "quality analyst", "operations"
    ]
    try:
        resp = requests.get(url, headers=HEADERS, timeout=10)
        if resp.status_code != 200:
            return results

        soup = BeautifulSoup(resp.text, "html.parser")
        detail_fetches = 0
        seen_urls = set()

        detail_links = [a for a in soup.select("a[href]") if "company-jobs/details" in a.get("href", "")]
        for a in detail_links:
            detail_url = a["href"]
            if detail_url.startswith("/"):
                detail_url = "https://infopark.in" + detail_url
            if detail_url in seen_urls:
                continue
            seen_urls.add(detail_url)

            card = a.parent.parent if a.parent and a.parent.parent else a.parent
            parts = [p.strip() for p in card.get_text(" | ", strip=True).split(" | ") if p.strip()]
            title = parts[0] if len(parts) >= 1 else ""
            comp = parts[1] if len(parts) >= 2 else ""
            if not title or not comp or not any(k in title.lower() for k in role_kws):
                continue

            contact_email = ""
            if detail_fetches < max_detail_fetch:
                try:
                    dr = requests.get(detail_url, headers=HEADERS, timeout=8)
                    if dr.status_code == 200:
                        extracted = email_finder.extract_emails_from_html(dr.text)
                        if extracted:
                            contact_email = extracted[0]
                    detail_fetches += 1
                except Exception:
                    pass

            results.append({
                "job_title": title,
                "company_name": comp,
                "country": "India",
                "city": "Infopark, Kochi, Kerala",
                "website": detail_url,
                "apply_url": detail_url,
                "contact_email": contact_email,
                "description": f"Live Infopark Kochi posting: {title} at {comp}",
                "source": "Infopark Kochi"
            })
    except Exception as e:
        print(f"Infopark fetch note: {e}")
    return results

def fetch_technopark_jobs(max_pages: int = 6, max_detail_fetch: int = 15) -> List[Dict[str, Any]]:
    """
    Crawls official Technopark Trivandrum live job portal API (technopark.in/api/paginated-jobs)
    and inspects job detail pages to extract verified company HR emails.
    """
    results = []
    detail_fetches = 0
    target_roles = [
        "odoo", "erp", "business analyst", "project manager",
        "product manager", "coordinator", "functional consultant",
        "implementation", "scrum", "qa ", "quality analyst",
        "operations executive", "support"
    ]
    for page in range(1, max_pages + 1):
        try:
            url = f"https://technopark.in/api/paginated-jobs?page={page}"
            resp = requests.get(url, headers=HEADERS, timeout=8)
            if resp.status_code != 200:
                break
            jobs = resp.json().get("data", [])
            if not jobs:
                break

            for item in jobs:
                title = (item.get("job_title") or "").strip()
                if not any(k in title.lower() for k in target_roles):
                    continue
                comp_obj = item.get("company") or {}
                comp = (comp_obj.get("company") if isinstance(comp_obj, dict) else str(comp_obj)).strip()
                jid = item.get("id")
                detail_url = f"https://technopark.in/job-details/{jid}" if jid else "https://technopark.in"

                contact_email = ""
                if jid and detail_fetches < max_detail_fetch:
                    try:
                        dr = requests.get(detail_url, headers=HEADERS, timeout=6)
                        if dr.status_code == 200:
                            extracted = email_finder.extract_emails_from_html(dr.text)
                            if extracted:
                                contact_email = extracted[0]
                        detail_fetches += 1
                    except Exception:
                        pass

                results.append({
                    "job_title": title,
                    "company_name": comp,
                    "country": "India",
                    "city": "Technopark, Trivandrum, Kerala",
                    "website": detail_url,
                    "apply_url": detail_url,
                    "contact_email": contact_email,
                    "description": f"Live Technopark Trivandrum posting: {title} at {comp}",
                    "source": "Technopark Trivandrum"
                })
        except Exception as e:
            print(f"Technopark fetch note: {e}")
            break
    return results

def fetch_arbeitnow_jobs() -> List[Dict[str, Any]]:
    """Crawls Arbeitnow public job board API for ERP/Odoo/PM/BA openings."""
    results = []
    url = "https://www.arbeitnow.com/api/job-board-api"
    try:
        resp = requests.get(url, headers=HEADERS, timeout=10)
        if resp.status_code == 200:
            jobs = resp.json().get("data", [])
            for item in jobs:
                title = item.get("title", "")
                desc = item.get("description", "")
                if any(k in title.lower() for k in [
                    "odoo", "erp", "business analyst", "project manager",
                    "functional consultant", "implementation"
                ]) or ("odoo" in desc.lower()):
                    results.append({
                        "job_title": title,
                        "company_name": item.get("company_name", ""),
                        "country": item.get("location", "Europe / Remote"),
                        "website": item.get("url", ""),
                        "apply_url": item.get("url", ""),
                        "description": desc[:600],
                        "source": "Arbeitnow"
                    })
    except Exception as e:
        print(f"Arbeitnow fetch note: {e}")
    return results

def sync_all_fresh_jobs(max_enrich: int = 10) -> Dict[str, Any]:
    """
    Aggregates fresh openings across all platforms, finds valid recruiter emails,
    verifies DNS MX records, and queues deliverable leads into SQLite.
    """
    all_jobs = []
    all_jobs.extend(fetch_technopark_jobs(max_pages=6, max_detail_fetch=max_enrich))
    all_jobs.extend(fetch_infopark_jobs(max_detail_fetch=max_enrich))
    all_jobs.extend(fetch_remoteok_jobs())
    all_jobs.extend(fetch_remotive_jobs())
    all_jobs.extend(fetch_jobicy_jobs())
    all_jobs.extend(fetch_arbeitnow_jobs())

    # Deduplicate by company name
    seen_companies = set()
    unique_jobs = []
    for j in all_jobs:
        c_name = j["company_name"].strip().lower()
        if c_name and c_name not in seen_companies:
            seen_companies.add(c_name)
            unique_jobs.append(j)

    stats = {
        "found_openings": len(unique_jobs),
        "added_to_queue": 0,
        "emails_discovered": 0,
        "mx_verified": 0,
        "mx_failed": 0
    }

    enriched_count = 0
    for j in unique_jobs:
        comp = j["company_name"]
        site = j.get("website", "")
        email = ""

        direct_email = j.get("contact_email", "").strip().lower()
        if direct_email:
            is_valid, reason = email_verifier.verify_email_deliverability(direct_email)
            if is_valid:
                email = direct_email
                stats["emails_discovered"] += 1
                stats["mx_verified"] += 1
            else:
                stats["mx_failed"] += 1

        # Crawl website for careers/HR email if no direct email yet
        is_aggregator_site = any(agg in site.lower() for agg in [
            "jobicy.com", "remoteok.", "remotive.", "indeed.com",
            "linkedin.com", "glassdoor.com", "monster.com", "ziprecruiter.com",
            "wellfound.com", "angel.co", "simplyhired.com", "arbeitnow.com",
            "infopark.in", "technopark.in"
        ])

        if not email and site and not is_aggregator_site and enriched_count < max_enrich:
            discovered = email_finder.find_emails_for_website(site, timeout=4, max_paths=5)
            if discovered:
                candidate_email = discovered[0]
                is_valid, reason = email_verifier.verify_email_deliverability(candidate_email)
                if is_valid and not any(agg in candidate_email for agg in ["jobicy", "remoteok", "remotive", "infopark"]):
                    email = candidate_email
                    stats["emails_discovered"] += 1
                    stats["mx_verified"] += 1
                else:
                    stats["mx_failed"] += 1
            enriched_count += 1

        # Never store empty aggregator stubs (no email and only aggregator URL)
        if not email and (not site or is_aggregator_site):
            continue

        pid = db.add_partner(
            company_name=comp,
            website=site if not is_aggregator_site else (f"https://{db.extract_domain(email)}" if email else site),
            contact_email=email,
            country=j.get("country", "Remote Global"),
            city=j.get("city", "Remote"),
            partner_tier=f"Live Opening: {j['job_title'][:45]}",
            source=j.get("source", "job_board")
        )
        if pid:
            if email:
                db.mark_email_verified(email)
            stats["added_to_queue"] += 1

    return stats
