"""Turn raw rows from the job boards into one clean job shape.

Everything that needs a decision (city, seniority, skills, category) is decided
here, once, so the site only ever reads normalised fields.
"""

import datetime as dt
import hashlib
import html
import re

# ---------------------------------------------------------------- text helpers

TAG_RE = re.compile(r"<[^>]+>")
WS_RE = re.compile(r"\s+")
AR_DIACRITICS = re.compile(r"[\u064B-\u0652\u0670\u0640]")


def strip_html(value):
    if not value:
        return ""
    text = TAG_RE.sub(" ", str(value))
    text = html.unescape(text)
    return WS_RE.sub(" ", text).strip()


def fold_arabic(text):
    """Normalise Arabic spelling variants so one city matches every spelling."""
    text = AR_DIACRITICS.sub("", text)
    text = (text.replace("أ", "ا").replace("إ", "ا").replace("آ", "ا")
                .replace("ى", "ي").replace("ة", "ه"))
    return text


def slug(text):
    return re.sub(r"[^a-z0-9\u0600-\u06FF]+", "-", (text or "").lower()).strip("-")


# ----------------------------------------------------------------------- cities

# keyword -> canonical English city name
CITY_KEYWORDS = {
    "cairo": [
        "cairo", "new cairo", "القاهره", "القاهرة الجديدة", "nasr city", "مدينه نصر",
        "heliopolis", "مصر الجديده", "maadi", "المعادي", "zamalek", "الزمالك",
        "mohandessin", "المهندسين", "downtown", "وسط البلد", "shorouk", "الشروق",
        "obour", "العبور", "badr city", "مدينه بدر", "rehab", "الرحاب", "madinaty",
        "مدينتي", "administrative capital", "العاصمه الاداريه", "tagamoa", "التجمع",
        "mostakbal", "المستقبل", "ain shams", "عين شمس", "abbaseya", "العباسيه",
        "shubra el kheima", "شبرا الخيمه", "heliopolis", "elkattameya", "القطاميه",
    ],
    "giza": [
        "giza", "الجيزه", "6th of october", "6 october", "السادس من اكتوبر", "اكتوبر",
        "sheikh zayed", "الشيخ زايد", "dokki", "الدقي", "haram", "الهرم", "faisal",
        "فيصل", "imbaba", "امبابه", "warraq", "الوراق", "hadayek", "الحدايق",
        "abu rawash", "ابو رواش", "smart village", "القرية الذكية",
    ],
    "alexandria": [
        "alexandria", "الاسكندريه", "الاسكندرية", "smouha", "سموحه", "sidi gaber",
        "سيدي جابر", "agami", "العجمي", "borg el arab", "برج العرب", "miami", "ميامي",
        "montazah", "المنتزه", "sporting", "سبورتنج",
    ],
    "sharqia": [
        "sharqia", "الشرقيه", "zagazig", "الزقازيق", "10th of ramadan",
        "العاشر من رمضان", "belbeis", "بلبيس", "minya el qamh", "منيا القمح",
        "faqous", "فاقوس", "hehya", "ههيا",
    ],
    "dakahlia": ["dakahlia", "الدقهليه", "mansoura", "المنصوره", "mit ghamr", "ميت غمر", "talkha", "طلخا"],
    "gharbia": ["gharbia", "الغربيه", "tanta", "طنطا", "mahalla", "المحله"],
    "monufia": ["monufia", "المنوفيه", "shebin", "شبين", "menouf", "منوف", "quwaysna", "قويسنا"],
    "qalyubia": ["qalyubia", "القليوبيه", "banha", "بنها", "qalyub", "قليوب", "khanka", "الخانكه"],
    "port said": ["port said", "بورسعيد", "بور سعيد"],
    "suez": ["suez", "السويس"],
    "ismailia": ["ismailia", "الاسماعيليه"],
    "damietta": ["damietta", "دمياط"],
    "kafr el sheikh": ["kafr el sheikh", "كفر الشيخ"],
    "beheira": ["beheira", "البحيره", "damanhour", "دمنهور", "kafr el dawwar", "كفر الدوار"],
    "fayoum": ["fayoum", "fayyum", "الفيوم"],
    "beni suef": ["beni suef", "بني سويف"],
    "minya": ["minya", "المنيا"],
    "assiut": ["assiut", "asyut", "اسيوط"],
    "sohag": ["sohag", "سوهاج"],
    "qena": ["qena", "قنا"],
    "luxor": ["luxor", "الاقصر"],
    "aswan": ["aswan", "اسوان"],
    "red sea": ["red sea", "البحر الاحمر", "hurghada", "الغردقه", "sharm el sheikh", "شرم الشيخ", "marsa alam", "مرسي علم", "safaga", "سفاجا"],
    "matrouh": ["matrouh", "مطروح", "marsa matrouh", "مرسي مطروح", "alamein", "العلمين", "الساحل الشمالي", "north coast"],
    "new valley": ["new valley", "الوادي الجديد", "kharga", "الخارجه"],
}

CITY_LABELS = {
    "cairo": ("Cairo", "القاهرة"),
    "giza": ("Giza", "الجيزة"),
    "alexandria": ("Alexandria", "الإسكندرية"),
    "sharqia": ("Sharqia", "الشرقية"),
    "dakahlia": ("Dakahlia", "الدقهلية"),
    "gharbia": ("Gharbia", "الغربية"),
    "monufia": ("Monufia", "المنوفية"),
    "qalyubia": ("Qalyubia", "القليوبية"),
    "port said": ("Port Said", "بورسعيد"),
    "suez": ("Suez", "السويس"),
    "ismailia": ("Ismailia", "الإسماعيلية"),
    "damietta": ("Damietta", "دمياط"),
    "kafr el sheikh": ("Kafr El Sheikh", "كفر الشيخ"),
    "beheira": ("Beheira", "البحيرة"),
    "fayoum": ("Fayoum", "الفيوم"),
    "beni suef": ("Beni Suef", "بني سويف"),
    "minya": ("Minya", "المنيا"),
    "assiut": ("Assiut", "أسيوط"),
    "sohag": ("Sohag", "سوهاج"),
    "qena": ("Qena", "قنا"),
    "luxor": ("Luxor", "الأقصر"),
    "aswan": ("Aswan", "أسوان"),
    "red sea": ("Red Sea", "البحر الأحمر"),
    "matrouh": ("Matrouh", "مطروح"),
    "new valley": ("New Valley", "الوادي الجديد"),
    "remote": ("Remote", "عن بعد"),
    "other": ("Egypt", "مصر"),
}


def detect_city(*values):
    haystack = fold_arabic(" ".join(str(v or "") for v in values).lower())
    if not haystack.strip():
        return "other"
    for city, keywords in CITY_KEYWORDS.items():
        for keyword in keywords:
            if fold_arabic(keyword) in haystack:
                return city
    return "other"


# -------------------------------------------------------------------- seniority

SENIORITY_RULES = [
    ("intern", [r"\bintern\b", r"internship", r"\btrainee\b", r"متدرب", r"تدريب"]),
    ("junior", [r"\bjunior\b", r"\bjr\.?\b", r"entry[- ]level", r"fresh grad", r"graduate program", r"مبتدئ", r"حديث التخرج"]),
    ("lead", [r"\blead\b", r"\bprincipal\b", r"\bhead of\b", r"\bdirector\b", r"\bchief\b", r"\bvp\b", r"\bmanager\b", r"مدير", r"رئيس"]),
    ("senior", [r"\bsenior\b", r"\bsr\.?\b", r"خبير"]),
    ("mid", [r"mid[- ]level", r"متوسط الخبرة"]),
]

SENIORITY_LABELS = {
    "intern": ("Internship", "تدريب"),
    "junior": ("Junior", "مبتدئ"),
    "mid": ("Mid level", "متوسط"),
    "senior": ("Senior", "خبير"),
    "lead": ("Lead / Manager", "قيادي"),
    "unknown": ("", ""),
}


def detect_seniority(title, description=""):
    haystack = (title or "").lower()
    for level, patterns in SENIORITY_RULES:
        for pattern in patterns:
            if re.search(pattern, haystack):
                return level
    return "unknown"


# --------------------------------------------------------------- arrangement

def detect_arrangement(is_remote, *values):
    haystack = " ".join(str(v or "") for v in values).lower()
    if re.search(r"hybrid|هجين|هجين", haystack):
        return "hybrid"
    if is_remote is True or re.search(r"\bremote\b|work from home|wfh|عن بعد|من المنزل|telecommut", haystack):
        return "remote"
    return "onsite"


ARRANGEMENT_LABELS = {
    "remote": ("Remote", "عن بعد"),
    "hybrid": ("Hybrid", "هجين"),
    "onsite": ("On-site", "حضوري"),
}


# ---------------------------------------------------------------- employment

def detect_employment(job_type, *values):
    haystack = " ".join(str(v or "") for v in values).lower()
    if re.search(r"intern", haystack):
        return "internship"
    if re.search(r"part[- ]?time|دوام جزئي", haystack):
        return "part-time"
    if re.search(r"contract|freelance|temporary|مؤقت|عقد", haystack):
        return "contract"
    if re.search(r"full[- ]?time|دوام كامل", haystack):
        return "full-time"
    return "unknown"


EMPLOYMENT_LABELS = {
    "full-time": ("Full time", "دوام كامل"),
    "part-time": ("Part time", "دوام جزئي"),
    "contract": ("Contract", "عقد"),
    "internship": ("Internship", "تدريب"),
    "unknown": ("", ""),
}


# ------------------------------------------------------------------- category

CATEGORY_RULES = [
    ("data", r"\bdata\b|\banalyst\b|analytics|business intelligence|\bbi\b|machine learning|\bml\b|\bai\b|scientist|statistic|تحليل"),
    ("software", r"developer|engineer.*(software|backend|frontend|full)|software|programmer|devops|\bsre\b|\bqa\b|tester|architect|\bweb\b|mobile|android|\bios\b|flutter|full stack|fullstack|backend|frontend|systems engineer|integration|\bapi\b"),
    ("design", r"designer|\bux\b|\bui\b|graphic|visual|motion|illustrat|مصمم"),
    ("product", r"product (manager|owner|lead)|منتج"),
    ("marketing", r"marketing|markteing|\bseo\b|social media|content|copywrit|brand|\bpr\b|communications|google ads|\bads\b|\bppc\b|e-commerce|ecommerce|تسويق"),
    ("sales", r"\bsales\b|business development|\bbd\b|account manager|retail|telesales|tele-sales|tender|quotation|مبيعات|مندوب"),
    ("finance", r"accountant|accounting|finance|financial|audit|tax|treasury|bookkeep|risk|fraud|compliance|regulatory|محاسب"),
    ("hr", r"\bhr\b|human resources|recruit|talent|payroll|موارد بشريه"),
    ("support", r"customer service|customer support|call ?cent(er|re)|help ?desk|technical support|partner support|advisor|appointment setter|خدمه العملاء"),
    ("healthcare", r"medical rep|pharmac|nurse|physician|doctor|dental|clinic|hospital|healthcare|صيدل|تمريض|طبيب"),
    ("hospitality", r"chef|waiter|barista|housekeep|restaurant|hotel|kitchen|front office|barista|hostess"),
    ("education", r"teacher|tutor|instructor|lecturer|trainer|education|academic|مدرس"),
    ("legal", r"lawyer|legal|attorney|counsel|paralegal|محام"),
    ("admin", r"admin|secretary|receptionist|executive assistant|personal assistant|office manager|data entry|coordinator|سكرتير|استقبال|إداري"),
    ("engineering", r"mechanical|electrical|civil|site engineer|production|maintenance|quality engineer|\bhse\b|safety|construction|commissioning|\bengineer\b|مهندس|فني"),
    ("operations", r"operations|operation|logistics|supply chain|procurement|warehouse|planner|scheduler|project manager|program manager|\bplanning\b|shift|محضر|عمليات"),
]

CATEGORY_LABELS = {
    "data": ("Data & Analytics", "بيانات وتحليل"),
    "software": ("Software", "برمجة"),
    "design": ("Design", "تصميم"),
    "product": ("Product", "منتج"),
    "marketing": ("Marketing", "تسويق"),
    "sales": ("Sales & BD", "مبيعات"),
    "finance": ("Finance", "مالية ومحاسبة"),
    "hr": ("HR", "موارد بشرية"),
    "support": ("Support", "دعم"),
    "engineering": ("Engineering", "هندسة"),
    "operations": ("Operations", "عمليات"),
    "healthcare": ("Healthcare", "صحة"),
    "hospitality": ("Hospitality", "ضيافة"),
    "education": ("Education", "تعليم"),
    "legal": ("Legal", "قانون"),
    "admin": ("Admin", "إداري"),
    "other": ("Other", "أخرى"),
}


def detect_category(title):
    haystack = (title or "").lower()
    for category, pattern in CATEGORY_RULES:
        if re.search(pattern, haystack):
            return category
    return "other"


# --------------------------------------------------------------------- skills

SKILLS = {
    "Python": r"\bpython\b",
    "SQL": r"\bsql\b",
    "Excel": r"\bexcel\b",
    "Power BI": r"power ?bi",
    "Tableau": r"\btableau\b",
    "Looker": r"\blooker\b",
    "Pandas": r"\bpandas\b",
    "NumPy": r"\bnumpy\b",
    "Spark": r"\bspark\b",
    "Hadoop": r"hadoop",
    "Airflow": r"airflow",
    "dbt": r"\bdbt\b",
    "Snowflake": r"snowflake",
    "BigQuery": r"bigquery",
    "Machine Learning": r"machine learning|\bml\b",
    "Deep Learning": r"deep learning",
    "NLP": r"\bnlp\b|natural language",
    "TensorFlow": r"tensorflow",
    "PyTorch": r"pytorch",
    "R": r"\br\b(?=,|/| programming| language)",
    "JavaScript": r"javascript|\bjs\b",
    "TypeScript": r"typescript",
    "React": r"\breact(\.js|js)?\b",
    "Next.js": r"next\.?js",
    "Angular": r"angular",
    "Vue": r"\bvue(\.js|js)?\b",
    "Node.js": r"node\.?js|\bnode\b",
    "HTML": r"\bhtml\b",
    "CSS": r"\bcss\b",
    "Tailwind": r"tailwind",
    "Java": r"\bjava\b(?!script)",
    "Spring": r"spring boot|\bspring\b",
    ".NET": r"\.net\b|dotnet",
    "C#": r"c#",
    "C++": r"c\+\+",
    "PHP": r"\bphp\b",
    "Laravel": r"laravel",
    "Django": r"django",
    "Flask": r"flask",
    "REST API": r"rest(ful)? api|\brest\b",
    "GraphQL": r"graphql",
    "AWS": r"\baws\b|amazon web services",
    "Azure": r"\bazure\b",
    "GCP": r"\bgcp\b|google cloud",
    "Docker": r"docker",
    "Kubernetes": r"kubernetes|\bk8s\b",
    "Terraform": r"terraform",
    "Git": r"\bgit\b|github|gitlab",
    "Linux": r"\blinux\b",
    "MongoDB": r"mongodb|mongo\b",
    "PostgreSQL": r"postgres",
    "MySQL": r"mysql",
    "Oracle": r"\boracle\b",
    "SQL Server": r"sql server",
    "Redis": r"\bredis\b",
    "Kafka": r"kafka",
    "Flutter": r"flutter",
    "React Native": r"react native",
    "Swift": r"\bswift\b",
    "Kotlin": r"kotlin",
    "Android": r"android",
    "iOS": r"\bios\b",
    "Unity": r"\bunity\b",
    "Figma": r"figma",
    "Photoshop": r"photoshop",
    "Illustrator": r"illustrator",
    "Adobe XD": r"adobe xd",
    "SEO": r"\bseo\b",
    "Google Analytics": r"google analytics|\bga4\b",
    "Salesforce": r"salesforce",
    "SAP": r"\bsap\b",
    "Odoo": r"odoo",
    "Jira": r"\bjira\b",
    "Agile": r"\bagile\b",
    "Scrum": r"scrum",
    "Power Query": r"power query",
    "VBA": r"\bvba\b",
    "MATLAB": r"matlab",
    "AutoCAD": r"autocad",
    "Revit": r"revit",
    "SolidWorks": r"solidworks",
    "Cybersecurity": r"cyber ?security|information security|infosec",
    "Networking": r"\bccna\b|\bccnp\b|networking",
}

SKILL_PATTERNS = {name: re.compile(pattern, re.I) for name, pattern in SKILLS.items()}


def detect_skills(*values):
    haystack = " ".join(str(v or "") for v in values)
    found = [name for name, pattern in SKILL_PATTERNS.items() if pattern.search(haystack)]
    return found[:10]


# ---------------------------------------------------------------------- dates

MONTHS = {m.lower(): i for i, m in enumerate(
    ["January", "February", "March", "April", "May", "June", "July",
     "August", "September", "October", "November", "December"], start=1)}


def parse_date(value, today=None):
    """Return an ISO date string, or today's date when the source gave nothing."""
    today = today or dt.date.today()
    if value is None or value == "":
        return today.isoformat()
    if isinstance(value, (int, float)):
        try:
            return dt.date.fromtimestamp(int(value)).isoformat()
        except (ValueError, OSError, OverflowError):
            return today.isoformat()
    text = str(value).strip()
    if not text:
        return today.isoformat()
    # already ISO
    match = re.match(r"(\d{4})-(\d{2})-(\d{2})", text)
    if match:
        return match.group(0)
    # "December 21, 2026"
    match = re.match(r"([A-Za-z]+)\s+(\d{1,2}),?\s+(\d{4})", text)
    if match and match.group(1).lower() in MONTHS:
        return dt.date(int(match.group(3)), MONTHS[match.group(1).lower()], int(match.group(2))).isoformat()
    # "21 December 2026"
    match = re.match(r"(\d{1,2})\s+([A-Za-z]+),?\s+(\d{4})", text)
    if match and match.group(2).lower() in MONTHS:
        return dt.date(int(match.group(3)), MONTHS[match.group(2).lower()], int(match.group(1))).isoformat()
    # relative
    lowered = text.lower()
    if "today" in lowered or "just posted" in lowered:
        return today.isoformat()
    match = re.search(r"(\d+)\s*\+?\s*day", lowered)
    if match:
        return (today - dt.timedelta(days=int(match.group(1)))).isoformat()
    match = re.search(r"(\d+)\s*\+?\s*hour", lowered)
    if match:
        return today.isoformat()
    return today.isoformat()


# ------------------------------------------------------------------- salaries

CURRENCY_SIGNS = {"EGP": "EGP", "USD": "USD", "EUR": "EUR", "SAR": "SAR", "AED": "AED", "GBP": "GBP"}


def salary_text(currency, minimum, maximum, interval):
    try:
        minimum = float(minimum) if minimum is not None else None
        maximum = float(maximum) if maximum is not None else None
    except (TypeError, ValueError):
        minimum = maximum = None
    if not minimum and not maximum:
        return None
    if (maximum or minimum or 0) < 100:
        return None
    code = CURRENCY_SIGNS.get(str(currency or "").upper(), None)
    if code is None and currency:
        code = str(currency).upper()[:3]
    prefix = code or ""

    def fmt(value):
        if value >= 1000:
            value = value / 1000
            return f"{value:,.0f}k".replace(".0k", "k")
        return f"{value:,.0f}"

    if minimum and maximum and minimum != maximum:
        body = f"{fmt(minimum)} - {fmt(maximum)}"
    else:
        body = fmt(minimum or maximum)
    period = {"YEARLY": "/yr", "MONTHLY": "/mo", "WEEKLY": "/wk", "DAILY": "/day", "HOURLY": "/hr"}.get(
        str(interval or "").upper(), "")
    return f"{prefix} {body}{period}".strip()


# ------------------------------------------------------------------ the record

def job_id(source, url, title, company):
    seed = f"{source}|{(url or '').split('?')[0]}|{slug(title)}|{slug(company)}"
    return hashlib.sha1(seed.encode("utf-8")).hexdigest()[:16]


def dedupe_key(title, company, city=""):
    return f"{slug(title)}|{slug(company)}|{city}"


def build_job(*, source, source_label, title, company, url, location="", city=None,
              description="", posted_date=None, job_type="", is_remote=None,
              currency=None, salary_min=None, salary_max=None, salary_interval=None,
              company_logo=None, today=None):
    today = today or dt.date.today()
    title = strip_html(title)[:180]
    company = strip_html(company)[:120] or "غير معلن"
    plain = strip_html(description)
    if city is None:
        city = detect_city(location, title, plain[:400])
    if city not in CITY_LABELS:
        city = "other"
    return {
        "id": job_id(source, url, title, company),
        "title": title,
        "company": company,
        "city": city,
        "seniority": detect_seniority(title, plain),
        "category": detect_category(title),
        "arrangement": detect_arrangement(is_remote, title, location, plain[:400]),
        "employment": detect_employment(job_type, title, plain[:400]),
        "skills": detect_skills(title, plain),
        "salary": salary_text(currency, salary_min, salary_max, salary_interval),
        "posted": parse_date(posted_date, today),
        "source": source,
        "source_label": source_label,
        "url": url,
        "logo": company_logo,
        "excerpt": plain[:320],
        "dedupe": dedupe_key(title, company, city),
    }
