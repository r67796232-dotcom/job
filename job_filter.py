import re


CATEGORY_RULES = (
    (
        "Data & AI",
        re.compile(
            r"\b(?:data|analytics)\s+(?:engineer|analyst|scientist|architect|developer)\b"
            r"|\b(?:business intelligence|machine learning|artificial intelligence)\b"
            r".*\b(?:engineer|analyst|scientist|developer|researcher)\b"
            r"|\b(?:ml|ai)\s+(?:engineer|scientist|developer|researcher)\b",
            re.IGNORECASE,
        ),
    ),
    (
        "DevOps & Cloud",
        re.compile(
            r"\b(?:devops|site reliability|platform|infrastructure)\s+"
            r"(?:engineer|developer|architect|specialist)\b"
            r"|\b(?:cloud|aws|azure|kubernetes)\s+"
            r"(?:engineer|architect|specialist|administrator)\b",
            re.IGNORECASE,
        ),
    ),
    (
        "Cybersecurity",
        re.compile(
            r"\b(?:cybersecurity|cyber security|information security)\b"
            r"|\bsecurity\s+(?:engineer|analyst|architect|specialist)\b",
            re.IGNORECASE,
        ),
    ),
    (
        "QA & Testing",
        re.compile(
            r"\b(?:qa|quality assurance)\s+(?:engineer|analyst|tester|specialist)\b"
            r"|\btest automation\b|\bsoftware tester\b",
            re.IGNORECASE,
        ),
    ),
    (
        "IT Support & Infrastructure",
        re.compile(
            r"\b(?:it|technical)\s+(?:support|specialist|administrator|analyst|consultant)\b"
            r"|\b(?:systems?|network|database)\s+"
            r"(?:administrator|engineer|analyst|architect)\b"
            r"|\b(?:help desk|service desk)\b",
            re.IGNORECASE,
        ),
    ),
    (
        "Product & UX",
        re.compile(
            r"\b(?:ui|ux|user interface|user experience)\s+"
            r"(?:designer|engineer|developer|researcher)\b"
            r"|\btechnical product manager\b"
            r"|\bproduct manager\b.*\b(?:software|technology|platform|data|ai)\b",
            re.IGNORECASE,
        ),
    ),
    (
        "Technical Documentation",
        re.compile(r"\btechnical writer\b", re.IGNORECASE),
    ),
    (
        "Software Development",
        re.compile(
            r"\b(?:software|application|web|front[- ]?end|back[- ]?end|full[- ]?stack|"
            r"mobile|android|ios|product)\s+"
            r"(?:engineer|developer|programmer|architect|designer)\b"
            r"|\b(?:developer|programmer)\b"
            r"|\b(?:python|java|javascript|typescript|php|golang|ruby|swift|kotlin|"
            r"react|angular|vue|node(?:\.js)?|c\+\+|c#)\b.*"
            r"\b(?:engineer|developer|programmer|architect)\b",
            re.IGNORECASE,
        ),
    ),
)

TECHNICAL_ROLE = re.compile(
    r"\b(?:engineer|developer|programmer|architect|analyst|administrator|"
    r"specialist|consultant|designer|researcher|tester|writer|technician)\b",
    re.IGNORECASE,
)

CATEGORY_LABELS = (
    ("Data & AI", re.compile(r"\b(?:data science|data analytics|business intelligence|machine learning)\b", re.I)),
    ("DevOps & Cloud", re.compile(r"\b(?:devops|cloud computing|site reliability)\b", re.I)),
    ("Cybersecurity", re.compile(r"\b(?:cybersecurity|information security)\b", re.I)),
    ("QA & Testing", re.compile(r"\b(?:quality assurance|software testing)\b", re.I)),
    ("IT Support & Infrastructure", re.compile(r"\b(?:information technology|it support|networking)\b", re.I)),
    ("Software Development", re.compile(r"\b(?:software development|software engineering|web development|programming)\b", re.I)),
)


def job_category(job):
    title = str(job.get("title") or "")
    for label, pattern in CATEGORY_RULES:
        if pattern.search(title):
            return label

    if TECHNICAL_ROLE.search(title):
        source_category = str(job.get("category") or "")
        for label, pattern in CATEGORY_LABELS:
            if pattern.search(source_category):
                return label
    return None


def is_it(job):
    return job_category(job) is not None
