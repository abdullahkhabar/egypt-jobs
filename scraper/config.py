"""Collector configuration: which sources run, what we search for, how old is too old."""

# Search terms sent to the job boards. Keep the list broad enough to cover the
# Egyptian market without hammering any single endpoint.
SEARCH_TERMS = [
    # tech
    "software engineer",
    "frontend developer",
    "backend developer",
    "full stack developer",
    "mobile developer",
    "data analyst",
    "data scientist",
    "devops engineer",
    "qa engineer",
    "ui ux designer",
    # business and office
    "product manager",
    "project manager",
    "business analyst",
    "accountant",
    "marketing specialist",
    "digital marketing",
    "sales representative",
    "customer service",
    "human resources",
    "graphic designer",
    "operations",
    # engineering
    "mechanical engineer",
    "electrical engineer",
    "civil engineer",
]

# A smaller list for the slower sources.
SEARCH_TERMS_SECONDARY = [
    "software engineer",
    "data analyst",
    "accountant",
    "sales",
    "customer service",
    "marketing",
]

LOCATION = "Egypt"

# How far back to ask each board for ads, in hours.
HOURS_OLD = 240  # 10 days

# Results requested per search term.
RESULTS_PER_TERM = 50

# Polite pause between requests to the same site, in seconds.
DELAY_BETWEEN_REQUESTS = 1.5

# A job is dropped from the dataset when no source has listed it for this many
# days, or when it was posted longer ago than MAX_POSTED_AGE_DAYS.
PRUNE_AFTER_DAYS = 21
MAX_POSTED_AGE_DAYS = 45

# SmartRecruiters companies that post Egypt-based roles.
SMARTRECRUITERS_COMPANIES = [
    "DeliveryHero",  # talabat Egypt, tMart and the wider Delivery Hero group in Cairo
]

# Sources run by default. Remove an entry to switch a source off.
ENABLED_SOURCES = [
    "indeed",
    "glassdoor",
    "amazon",
    "smartrecruiters",
    "remoteok",
]
