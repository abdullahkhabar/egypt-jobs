# Egypt Jobs Index — فهرس وظائف مصر

A self-updating index of Egyptian job listings, rebuilt every day at 03:30 UTC by a GitHub Action and served as a fast, searchable static site in Arabic and English.

**Live site:** https://egypt-jobs-esx6.vercel.app/

---

## What it does

- Collects job postings from several Egyptian and remote job boards every morning.
- Normalises them into one schema: title, company, location, category, seniority, source, posting date, link.
- Deduplicates by company + title + location, so the same job posted on three boards appears once.
- Publishes a single `data/jobs.json` that the frontend reads, plus a per-source health report so a broken scraper is visible instead of silent.
- The site is static: no server, no database, no build step. Vercel redeploys automatically on every data commit.

## Current coverage

| Source | Status |
| --- | --- |
| Indeed Egypt | collected |
| Glassdoor Egypt | collected |
| Amazon Jobs (Egypt) | collected |
| talabat | collected |
| Remote OK (remote roles open to Egypt) | collected |

Wuzzuf, Bayt, GulfTalent and LinkedIn are intentionally not scraped: they block datacenter IPs and their terms prohibit automated collection.

## How the daily update works

```
03:30 UTC  GitHub Actions runs scraper/collect.py
           → writes data/jobs.json + data/sources.json
           → commits to main as "chore: daily refresh"
           → Vercel detects the commit and redeploys
```

Nothing is scheduled inside Vercel, and no personal machine has to stay on.

## Project structure

```
.
├── .github/workflows/update.yml   # the daily job
├── scraper/                       # Python collectors, one module per source
│   ├── collect.py                 # entry point: run all sources, normalise, dedupe
│   ├── sources/                   # indeed.py, glassdoor.py, amazon.py, talabat.py, remoteok.py
│   └── requirements.txt
├── data/
│   ├── jobs.json                  # the dataset the site reads
│   └── sources.json               # per-source run status, counts, timing, errors
├── assets/
│   ├── style.css
│   └── app.js                     # search, filters, sorting, rendering
├── index.html
└── README.md
```

## Running it locally

```bash
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r scraper/requirements.txt
python scraper/collect.py        # rewrites data/jobs.json

python -m http.server 8000       # then open http://localhost:8000
```

## Frontend

Plain HTML, CSS and JavaScript — no framework, no bundler. Arabic-first with full RTL and an English toggle. Search, source filter, category filter, seniority filter and sort by date are all client-side over the JSON file, so the page stays fast with no API.

## Notes and limits

- Listings are public postings captured at collection time. A job may be closed by the time you click it; the link always points to the original board.
- Salaries are only shown when the source publishes them. Nothing is estimated or inferred.
- Collection respects each source's `robots.txt` and rate limits, and identifies itself honestly.
- This is a personal data project, not a job board, and it does not accept postings.

## Licence

Code: MIT. The job data belongs to the boards it was collected from.
