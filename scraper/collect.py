#!/usr/bin/env python3
"""Collect Egypt job ads from every enabled source and write data/jobs.json.

Run:  python scraper/collect.py
      python scraper/collect.py --sources indeed,amazon --terms 5
"""

import argparse
import datetime as dt
import json
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import config  # noqa: E402
import sources  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA_FILE = os.path.join(ROOT, "data", "jobs.json")

SOURCE_PRIORITY = {"indeed": 0, "amazon": 1, "smartrecruiters": 2, "glassdoor": 3, "remoteok": 4}

FIELDS = ["id", "title", "company", "city", "seniority", "category", "arrangement",
          "employment", "skills", "salary", "posted", "first_seen", "last_seen",
          "source", "source_label", "url", "logo", "excerpt"]


def load_existing(path):
    """Return (jobs, previous source statuses) from the stored dataset."""
    if not os.path.exists(path):
        return [], {}
    try:
        with open(path, encoding="utf-8") as handle:
            payload = json.load(handle)
    except (ValueError, OSError):
        return [], {}
    previous = {entry.get("id"): entry for entry in payload.get("sources", []) if entry.get("id")}
    return payload.get("jobs", []), previous


def merge(existing, fresh, today):
    """Merge today's harvest into the stored dataset.

    The same ad seen on two boards becomes one row and keeps the highest-priority
    source. Two postings from the *same* board with the same title, company and
    city stay separate, because employers do list several openings that way.
    """
    stored = {}
    for job in existing:
        key = job.get("key") or job.get("dedupe") or job["id"]
        job["key"] = key
        stored[key] = job

    for job in fresh:
        key = job["dedupe"]
        current = stored.get(key)
        if current is not None and current.get("source") == job["source"] and current.get("url") != job["url"]:
            key = f"{job['dedupe']}~{job['id']}"
            current = stored.get(key)
        if current is None:
            job["key"] = key
            job["first_seen"] = today
            job["last_seen"] = today
            stored[key] = job
            continue
        current["last_seen"] = today
        # keep the richer record: better source, or more skills, or a salary
        if SOURCE_PRIORITY.get(job["source"], 9) < SOURCE_PRIORITY.get(current.get("source"), 9):
            for field in FIELDS:
                if field in job and job[field]:
                    current[field] = job[field]
        else:
            if not current.get("salary") and job.get("salary"):
                current["salary"] = job["salary"]
            if len(job.get("skills") or []) > len(current.get("skills") or []):
                current["skills"] = job["skills"]
        current["posted"] = min(current.get("posted") or today, job.get("posted") or today)

    return stored


def prune(stored, today, max_age_days, max_posted_age_days=None):
    """Drop ads nobody has listed for a while, and ads posted too long ago."""
    max_posted_age_days = max_posted_age_days or config.MAX_POSTED_AGE_DAYS
    today_date = dt.date.fromisoformat(today)
    kept = {}
    for key, job in stored.items():
        try:
            last_seen = dt.date.fromisoformat(job.get("last_seen") or today)
        except ValueError:
            last_seen = today_date
        try:
            posted = dt.date.fromisoformat(job.get("posted") or today)
        except ValueError:
            posted = today_date
        if (today_date - last_seen).days > max_age_days:
            continue
        if (today_date - posted).days > max_posted_age_days:
            continue
        kept[key] = job
    return kept


def main():
    parser = argparse.ArgumentParser(description="Collect Egypt job ads into data/jobs.json")
    parser.add_argument("--sources", default=",".join(config.ENABLED_SOURCES),
                        help="comma separated source ids")
    parser.add_argument("--terms", type=int, default=0,
                        help="only use the first N search terms (quick test run)")
    parser.add_argument("--out", default=DATA_FILE)
    parser.add_argument("--no-merge", action="store_true",
                        help="ignore the existing dataset and start fresh")
    parser.add_argument("--max-age-days", type=int, default=config.PRUNE_AFTER_DAYS)
    args = parser.parse_args()

    if args.terms:
        config.SEARCH_TERMS = config.SEARCH_TERMS[:args.terms]
        config.SEARCH_TERMS_SECONDARY = config.SEARCH_TERMS_SECONDARY[:max(2, args.terms // 4)]

    today = dt.date.today().isoformat()
    wanted = [name.strip() for name in args.sources.split(",") if name.strip() in sources.SOURCES]
    if not wanted:
        print("No known sources selected.")
        return 1

    existing, previous_status = ([], {}) if args.no_merge else load_existing(args.out)
    print(f"Existing dataset: {len(existing)} jobs")

    fresh = []
    status = []
    for name in wanted:
        print(f"\n→ {name}")
        started = time.time()
        try:
            found = sources.SOURCES[name]()
            elapsed = round(time.time() - started, 1)
            fresh.extend(found)
            status.append({"id": name, "ok": len(found) > 0, "count": len(found),
                           "duration_s": elapsed, "error": None if found else "returned no ads"})
            print(f"  {len(found)} ads in {elapsed}s")
        except Exception as error:
            elapsed = round(time.time() - started, 1)
            status.append({"id": name, "ok": False, "count": 0, "duration_s": elapsed,
                           "error": f"{type(error).__name__}: {str(error)[:200]}"})
            print(f"  FAILED after {elapsed}s: {type(error).__name__}: {str(error)[:200]}")

    stored = merge(existing, fresh, today)
    stored = prune(stored, today, args.max_age_days)

    jobs = sorted(stored.values(), key=lambda job: (job.get("posted") or "", job.get("title") or ""), reverse=True)
    for job in jobs:
        for field in list(job):
            if field not in FIELDS and field not in ("dedupe", "key"):
                job.pop(field)

    counts = {}
    for job in jobs:
        counts[job["source"]] = counts.get(job["source"], 0) + 1
    for entry in status:
        entry["in_dataset"] = counts.get(entry["id"], 0)
        entry["label"] = {
            "indeed": "Indeed Egypt",
            "glassdoor": "Glassdoor Egypt",
            "amazon": "Amazon Egypt",
            "smartrecruiters": "SmartRecruiters (talabat / Delivery Hero)",
            "remoteok": "Remote OK (remote, open to Egypt)",
        }.get(entry["id"], entry["id"])

    # keep the last known status of sources that did not run this time
    by_id = {entry["id"]: entry for entry in status}
    for source_id, entry in previous_status.items():
        if source_id not in by_id:
            entry = dict(entry)
            entry["in_dataset"] = counts.get(source_id, 0)
            by_id[source_id] = entry
    status = sorted(by_id.values(), key=lambda entry: (-entry.get("in_dataset", 0), entry["id"]))

    new_today = sum(1 for job in jobs if job.get("first_seen") == today)
    payload = {
        "generated_at": dt.datetime.now().astimezone().isoformat(timespec="seconds"),
        "total": len(jobs),
        "new_today": new_today,
        "sources": status,
        "jobs": jobs,
    }

    os.makedirs(os.path.dirname(os.path.abspath(args.out)), exist_ok=True)
    with open(args.out, "w", encoding="utf-8") as handle:
        json.dump(payload, handle, ensure_ascii=False, separators=(",", ":"))

    size_kb = os.path.getsize(args.out) / 1024
    print(f"\nWrote {len(jobs)} jobs ({new_today} new today) to {args.out} — {size_kb:.0f} KB")
    for entry in status:
        print(f"  {entry['label']}: {'ok' if entry['ok'] else 'FAILED'} "
              f"{entry['count']} fetched, {entry['in_dataset']} in dataset"
              + (f" — {entry['error']}" if entry["error"] else ""))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
