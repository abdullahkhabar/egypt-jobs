"""One adapter per source. Each adapter returns a list of normalised jobs.

Only public endpoints are used: the official JSON APIs of Amazon Jobs and
SmartRecruiters, the public Remote OK feed, and the Indeed / Glassdoor search
pages read through the `python-jobspy` library. Sites that answer a datacenter
with a Cloudflare challenge (Wuzzuf, Bayt, GulfTalent, LinkedIn) are deliberately
not here.
"""

import json
import time
import urllib.error
import urllib.parse
import urllib.request

import config
import normalise

USER_AGENT = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/126.0 Safari/537.36"
)


def _get_json(url, timeout=25):
    request = urllib.request.Request(url, headers={
        "User-Agent": USER_AGENT,
        "Accept": "application/json",
    })
    with urllib.request.urlopen(request, timeout=timeout) as response:
        return json.loads(response.read().decode("utf-8", "replace"))



def _salary_fields(row):
    """Only trust a salary the employer printed, not a board's estimate."""
    source = str(row.get("salary_source") or "").lower()
    if not source.startswith("direct"):
        return {}
    return {
        "currency": row.get("currency"),
        "salary_min": row.get("min_amount"),
        "salary_max": row.get("max_amount"),
        "salary_interval": row.get("interval"),
    }


# ------------------------------------------------------------------- Indeed

def fetch_indeed():
    from jobspy import scrape_jobs  # imported here so other sources still run without it

    jobs = []
    for index, term in enumerate(config.SEARCH_TERMS):
        try:
            frame = scrape_jobs(
                site_name=["indeed"],
                search_term=term,
                location=config.LOCATION,
                results_wanted=config.RESULTS_PER_TERM,
                hours_old=config.HOURS_OLD,
                country_indeed="egypt",
                verbose=0,
            )
        except Exception as error:  # one bad term must not kill the run
            print(f"  indeed/{term}: {type(error).__name__} {str(error)[:120]}")
            continue
        if frame is None or len(frame) == 0:
            continue
        for row in frame.to_dict("records"):
            url = row.get("job_url") or row.get("job_url_direct")
            if not url:
                continue
            jobs.append(normalise.build_job(
                source="indeed",
                source_label="Indeed Egypt",
                title=row.get("title"),
                company=row.get("company"),
                url=url,
                location=row.get("location"),
                description=row.get("description"),
                posted_date=row.get("date_posted"),
                job_type=row.get("job_type"),
                is_remote=row.get("is_remote"),
                company_logo=row.get("company_logo"),
                **_salary_fields(row),
            ))
        if index < len(config.SEARCH_TERMS) - 1:
            time.sleep(config.DELAY_BETWEEN_REQUESTS)
    return jobs


# ----------------------------------------------------------------- Glassdoor

def fetch_glassdoor():
    from jobspy import scrape_jobs

    jobs = []
    for index, term in enumerate(config.SEARCH_TERMS_SECONDARY):
        try:
            frame = scrape_jobs(
                site_name=["glassdoor"],
                search_term=term,
                location=config.LOCATION,
                results_wanted=30,
                hours_old=config.HOURS_OLD,
                verbose=0,
            )
        except Exception as error:
            print(f"  glassdoor/{term}: {type(error).__name__} {str(error)[:120]}")
            continue
        if frame is None or len(frame) == 0:
            continue
        for row in frame.to_dict("records"):
            url = row.get("job_url") or row.get("job_url_direct")
            if not url:
                continue
            jobs.append(normalise.build_job(
                source="glassdoor",
                source_label="Glassdoor Egypt",
                title=row.get("title"),
                company=row.get("company"),
                url=url,
                location=row.get("location"),
                description=row.get("description"),
                posted_date=row.get("date_posted"),
                job_type=row.get("job_type"),
                is_remote=row.get("is_remote"),
                **_salary_fields(row),
            ))
        if index < len(config.SEARCH_TERMS_SECONDARY) - 1:
            time.sleep(config.DELAY_BETWEEN_REQUESTS)
    return jobs


# --------------------------------------------------------------- Amazon Jobs

def fetch_amazon():
    jobs = []
    offset = 0
    while True:
        url = ("https://www.amazon.jobs/en/search.json?country=EGY&result_limit=100"
               f"&offset={offset}&sort=recent")
        payload = _get_json(url)
        batch = payload.get("jobs") or []
        if not batch:
            break
        for row in batch:
            path = row.get("job_path") or ""
            if not path:
                continue
            jobs.append(normalise.build_job(
                source="amazon",
                source_label="Amazon Egypt",
                title=row.get("title"),
                company=row.get("company_name") or "Amazon",
                url="https://www.amazon.jobs" + path,
                location=row.get("location") or row.get("normalized_location"),
                description=(row.get("description_short") or row.get("description") or ""),
                posted_date=row.get("posted_date"),
                job_type=row.get("job_schedule_type"),
            ))
        offset += len(batch)
        if offset >= int(payload.get("hits") or 0) or offset > 500:
            break
        time.sleep(0.5)
    return jobs


# ------------------------------------------------------------- SmartRecruiters

def fetch_smartrecruiters():
    jobs = []
    for company in config.SMARTRECRUITERS_COMPANIES:
        offset = 0
        while True:
            url = (f"https://api.smartrecruiters.com/v1/companies/{company}"
                   f"/postings?country=eg&limit=100&offset={offset}")
            try:
                payload = _get_json(url)
            except Exception as error:
                print(f"  smartrecruiters/{company}: {type(error).__name__} {str(error)[:100]}")
                break
            batch = payload.get("content") or []
            if not batch:
                break
            for row in batch:
                location = row.get("location") or {}
                city_text = " ".join(str(location.get(key) or "") for key in ("city", "region", "country"))
                detail = ""
                try:
                    detail_payload = _get_json(
                        f"https://api.smartrecruiters.com/v1/companies/{company}/postings/{row.get('id')}")
                    sections = (detail_payload.get("jobAd") or {}).get("sections") or {}
                    detail = (sections.get("jobDescription") or {}).get("text") or ""
                    time.sleep(0.2)
                except Exception:
                    detail = ""
                jobs.append(normalise.build_job(
                    source="smartrecruiters",
                    source_label=f"SmartRecruiters · {company}",
                    title=row.get("name"),
                    company=row.get("company", {}).get("name") if isinstance(row.get("company"), dict) else company,
                    url=f"https://jobs.smartrecruiters.com/{company}/{row.get('id')}",
                    location=city_text,
                    description=detail,
                    posted_date=row.get("releasedDate"),
                    job_type=row.get("typeOfEmployment", {}).get("label") if isinstance(row.get("typeOfEmployment"), dict) else "",
                    is_remote=bool(location.get("remote")),
                ))
            offset += len(batch)
            if offset >= int(payload.get("totalFound") or 0):
                break
            time.sleep(0.3)
    return jobs


# ------------------------------------------------------------------ Remote OK

REMOTE_OK_REGIONS = ("worldwide", "emea", "anywhere", "africa", "mena", "middle east")


def fetch_remoteok():
    payload = _get_json("https://remoteok.com/api")
    jobs = []
    for row in payload:
        if not isinstance(row, dict) or "position" not in row:
            continue  # the first element is the API's legal notice
        region = str(row.get("location") or "").lower()
        if region and not any(token in region for token in REMOTE_OK_REGIONS):
            continue
        url = row.get("url") or row.get("apply_url")
        if not url:
            continue
        jobs.append(normalise.build_job(
            source="remoteok",
            source_label="Remote OK",
            title=row.get("position"),
            company=row.get("company"),
            url=url,
            location="Remote",
            city="remote",
            description=row.get("description"),
            posted_date=row.get("date") or row.get("epoch"),
            is_remote=True,
            salary_min=row.get("salary_min") or None,
            salary_max=row.get("salary_max") or None,
            salary_interval="YEARLY" if row.get("salary_min") else None,
            currency="USD",
            company_logo=row.get("company_logo"),
        ))
        if len(jobs) >= 120:
            break
    return jobs


SOURCES = {
    "indeed": fetch_indeed,
    "glassdoor": fetch_glassdoor,
    "amazon": fetch_amazon,
    "smartrecruiters": fetch_smartrecruiters,
    "remoteok": fetch_remoteok,
}
