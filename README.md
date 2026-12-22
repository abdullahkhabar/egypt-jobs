# Egypt Jobs Index — فهرس وظائف مصر

An aggregator for the Egyptian job market. A Python collector pulls listings from
several job boards every day, normalises them into one schema, and writes a single
JSON file. The site is static: it reads that file in the browser, so there is no
server, no database and no API keys to manage.

**Live site:** _add your Vercel URL here_
**Data refreshed:** every day at 03:30 UTC by GitHub Actions.

- 400+ listings per run, collected from 5 sources
- Arabic (RTL) and English, one click to switch
- Search plus filters for city, field, level, source and work arrangement
- Every card links to the original ad; nothing is re-hosted
- Per-source counts and per-source status, so a failed source is visible, not hidden

---

## Sources

| Source | How it is read | Coverage |
| --- | --- | --- |
| Indeed Egypt | `python-jobspy` (`country_indeed="egypt"`) | The bulk of the listings, all fields |
| Glassdoor Egypt | `python-jobspy` | Secondary, overlaps Indeed |
| Amazon Jobs | official JSON endpoint `amazon.jobs/en/search.json?country=EGY` | Amazon and Souq Egypt roles |
| SmartRecruiters | official public API, company `DeliveryHero` | talabat / tMart / Delivery Hero in Cairo |
| Remote OK | public JSON feed, filtered to Worldwide / EMEA / MENA | Remote roles a candidate in Egypt can take |

**Not included, on purpose.** Wuzzuf, Bayt, GulfTalent, LinkedIn and Indeed's HTML
pages answer a datacenter IP with HTTP 403 or a Cloudflare challenge. They are not
scraped here, and no source is read through a logged-in session. If you add a
source, add it as a module in `scraper/sources.py` and register it in `SOURCES`.

## How it works

```
GitHub Actions (cron, daily)
        │
        ▼
scraper/collect.py ──► scraper/sources.py   one adapter per source
        │            └─► scraper/normalise.py  city, seniority, skills, category,
        │                                       work arrangement, salary, dates
        ▼
data/jobs.json        one file: meta + every listing
        │
        ▼
index.html + assets/  static site, fetches data/jobs.json
        │
        ▼
Vercel redeploys on the commit
```

Every run **merges** into the stored dataset instead of overwriting it:

- a listing seen on two boards becomes one row and keeps the highest-priority source;
- two different openings with the same title at the same employer stay separate;
- `first_seen` / `last_seen` are tracked, and a listing is dropped after 21 days
  without being seen again, or 45 days after it was posted;
- if a source fails, its previous listings stay on the site and the source shows as
  failed in the table at the bottom of the page.

## Data shape

`data/jobs.json`

```json
{
  "generated_at": "2026-12-22T05:15:00+02:00",
  "total": 420,
  "new_today": 96,
  "sources": [
    {"id": "indeed", "label": "Indeed Egypt", "ok": true, "count": 571, "in_dataset": 364}
  ],
  "jobs": [
    {
      "id": "5b65e4a198510012",
      "title": "Data Analyst",
      "company": "Example LLC",
      "city": "cairo",
      "seniority": "junior",
      "category": "data",
      "arrangement": "onsite",
      "employment": "full-time",
      "skills": ["SQL", "Power BI", "Excel"],
      "salary": "EGP 18k - 22k/mo",
      "posted": "2026-12-21",
      "first_seen": "2026-12-22",
      "last_seen": "2026-12-22",
      "source": "indeed",
      "source_label": "Indeed Egypt",
      "url": "https://eg.indeed.com/viewjob?jk=...",
      "logo": null,
      "excerpt": "First 320 characters of the ad…"
    }
  ]
}
```

`city`, `seniority`, `category` and `arrangement` are controlled values — see the
label maps at the top of `assets/app.js`. `salary` is only filled when the employer
printed a range; a board's own estimate is never shown as a salary.

## Run it locally

```bash
python3 -m pip install -r requirements.txt
python3 scraper/collect.py                 # all sources
python3 scraper/collect.py --sources amazon,smartrecruiters   # a subset
python3 scraper/collect.py --terms 3       # quick run, first 3 search terms

python3 -m http.server 8000                # then open http://localhost:8000
```

The site needs to be served over HTTP: opening `index.html` from the file system
blocks the `fetch` of `data/jobs.json` in most browsers.

Edit the search terms, the companies and the pruning window in `scraper/config.py`.

## Publish it

1. Create an empty repository on GitHub and push this folder:

   ```bash
   git init && git add . && git commit -m "Egypt jobs index"
   git branch -M main
   git remote add origin https://github.com/<you>/egypt-jobs.git
   git push -u origin main
   ```

2. Import the repo at [vercel.com/new](https://vercel.com/new). It is a static site
   with `index.html` at the root, so there is no build step and no settings to change.

3. The workflow in `.github/workflows/update.yml` runs daily, commits the refreshed
   `data/jobs.json`, and Vercel redeploys on that commit. You can also trigger it by
   hand from the Actions tab (`workflow_dispatch`).

Nothing needs to stay running between runs.

> **If you upload through the GitHub website:** the web uploader can skip folders
> whose name starts with a dot, so `.github/workflows/update.yml` may not arrive.
> If it is missing after the upload, open the repo, choose **Add file → Create new
> file**, name it `.github/workflows/update.yml`, and paste the contents of
> `update.workflow.yml` from this folder. Commit, then run it once from the
> **Actions** tab to check it works.

## Honest limits

- **The numbers describe what was listed when the collector ran**, not the whole
  labour market. The site says so on the page.
- **Indeed and Glassdoor are read through a scraping library.** They can change their
  markup or block an IP range at any time; the jobspy project ships updates for that.
  If a run returns zero from a source, the site keeps the last listings and marks the
  source failed. Scraping those two boards is also against their terms of service —
  that is the trade-off for having the volume. The three API sources are unaffected.
- **GitHub Actions runs on datacenter IPs.** A board that answers a laptop can still
  answer a runner with a block. If Indeed starts returning nothing from Actions but
  works locally, that is why.
- **Deduplication is by title + company + city.** Two genuinely different openings
  with the same title at the same employer in the same city may merge into one.
- **Listings belong to the sources.** Cards link out; applications happen on the
  original site. Remote OK asks for a followed link back, which the site keeps.
