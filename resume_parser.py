"""
Resume Parser Service
=====================
Extracts structured data from raw resume text:
  - Candidate name
  - Email & phone
  - Skills list
  - Education details
  - Years of experience
  - CGPA / GPA
"""

from __future__ import annotations
import re
import io

# PDF extraction — try PyPDF2 then pdfminer as fallback
try:
    import PyPDF2
    PDF_BACKEND = "pypdf2"
except ImportError:
    PDF_BACKEND = None

try:
    from pdfminer.high_level import extract_text as pdfminer_extract
    PDF_BACKEND = PDF_BACKEND or "pdfminer"
except ImportError:
    pass


# ─── PDF text extraction ─────────────────────────────────────────────────────

def extract_text_from_pdf(file_bytes: bytes) -> str:
    """Extract raw text from PDF bytes."""
    if PDF_BACKEND == "pypdf2":
        reader = PyPDF2.PdfReader(io.BytesIO(file_bytes))
        pages = [page.extract_text() or "" for page in reader.pages]
        return "\n".join(pages)
    elif PDF_BACKEND == "pdfminer":
        return pdfminer_extract(io.BytesIO(file_bytes))
    else:
        # Fallback: treat as plain text
        return file_bytes.decode("utf-8", errors="ignore")


def extract_text_from_upload(file_bytes: bytes, filename: str) -> str:
    """Route extraction based on file extension."""
    ext = filename.rsplit(".", 1)[-1].lower()
    if ext == "pdf":
        return extract_text_from_pdf(file_bytes)
    else:
        return file_bytes.decode("utf-8", errors="ignore")


# ─── field extractors ────────────────────────────────────────────────────────

# Common tech skills vocabulary (expandable)
SKILL_KEYWORDS = [
    "python", "java", "javascript", "typescript", "c++", "c#", "go", "rust",
    "react", "angular", "vue", "node", "django", "flask", "fastapi", "spring",
    "sql", "mysql", "postgresql", "mongodb", "redis", "elasticsearch",
    "docker", "kubernetes", "aws", "azure", "gcp", "terraform", "ansible",
    "machine learning", "deep learning", "nlp", "computer vision", "pytorch",
    "tensorflow", "scikit-learn", "pandas", "numpy", "hadoop", "spark",
    "git", "linux", "rest", "graphql", "microservices", "agile", "scrum",
    "html", "css", "sass", "webpack", "figma", "photoshop",
    "data analysis", "data science", "statistics", "r", "matlab",
    "swift", "kotlin", "flutter", "react native", "android", "ios",
    "cybersecurity", "penetration testing", "network", "devops", "ci/cd",
]


def extract_name(text: str) -> str:
    """
    Heuristic: the candidate name is usually on the first non-empty line.
    Filter out lines that look like section headers or email addresses.
    """
    for line in text.split("\n"):
        line = line.strip()
        if not line or len(line) < 3:
            continue
        # Skip lines with common header words or email/url patterns
        if re.search(r"@|http|resume|curriculum|vitae|cv\b", line, re.I):
            continue
        if re.search(r"\b(education|experience|skills|summary|objective)\b", line, re.I):
            continue
        # Accept lines that look like a name (2-4 words, mostly alpha)
        words = line.split()
        if 2 <= len(words) <= 5 and all(re.match(r"[A-Za-z\-'.]+$", w) for w in words):
            return line.title()
    return "Unknown Candidate"


def extract_email(text: str) -> str:
    match = re.search(r"[\w.\-+]+@[\w.\-]+\.[a-zA-Z]{2,}", text)
    return match.group(0) if match else ""


def extract_phone(text: str) -> str:
    match = re.search(
        r"(\+?\d[\d\s\-().]{7,14}\d)",
        text,
    )
    return match.group(0).strip() if match else ""


def extract_skills(text: str) -> list[str]:
    """Match known skill keywords against resume text (case-insensitive)."""
    text_lower = text.lower()
    found = []
    for skill in SKILL_KEYWORDS:
        # whole-word match using word boundaries
        pattern = r"\b" + re.escape(skill) + r"\b"
        if re.search(pattern, text_lower):
            found.append(skill)
    return found


def extract_experience(text: str) -> float:
    """
    Extract years of experience.
    Looks for patterns like "5 years", "3+ years experience", etc.
    Falls back to counting 'year ranges' like "2018 – 2023".
    """
    # Pattern 1: explicit years mentioned
    matches = re.findall(
        r"(\d+\.?\d*)\s*\+?\s*years?\s*(of\s+)?(experience|exp|work)?",
        text, re.I,
    )
    if matches:
        values = [float(m[0]) for m in matches if float(m[0]) < 50]
        if values:
            return round(max(values), 1)

    # Pattern 2: count year ranges e.g. 2018–2022
    ranges = re.findall(r"(20\d\d|19\d\d)\s*[-–—to]+\s*(20\d\d|present|current)", text, re.I)
    if ranges:
        years = 0
        import datetime
        current_year = datetime.date.today().year
        for start, end in ranges:
            end_year = current_year if end.lower() in ("present", "current") else int(end)
            years += max(0, end_year - int(start))
        return round(min(years, 40), 1)

    return 0.0


def extract_cgpa(text: str) -> float:
    """
    Extract CGPA / GPA value.
    Handles patterns like "CGPA: 3.8", "GPA 3.5/4.0", "8.7/10".
    """
    # 4.0 scale
    match = re.search(r"(?:cgpa|gpa)[:\s]*([0-4](?:\.\d{1,2})?)\s*/?\s*4(?:\.0)?", text, re.I)
    if match:
        return float(match.group(1))

    # 10 scale → convert to 4.0
    match = re.search(r"(?:cgpa|gpa)[:\s]*([0-9](?:\.\d{1,2})?)\s*/\s*10", text, re.I)
    if match:
        return round(float(match.group(1)) / 10 * 4.0, 2)

    # Bare GPA-like number near keyword
    match = re.search(r"(?:cgpa|gpa)[:\s]*(\d\.\d{1,2})", text, re.I)
    if match:
        val = float(match.group(1))
        return val if val <= 4.0 else round(val / 10 * 4.0, 2)

    return 0.0


def extract_education(text: str) -> dict:
    """
    Extract highest degree and institution (heuristic).
    """
    degree_patterns = [
        (r"\b(ph\.?d|doctorate)\b", "PhD"),
        (r"\bm\.?s\.?\b|\bmaster(?:s)? of science\b", "M.S."),
        (r"\bm\.?b\.?a\.?\b|\bmaster(?:s)? of business\b", "MBA"),
        (r"\bm\.?e\.?\b|\bmaster(?:s)? of engineering\b", "M.E."),
        (r"\bm\.?tech\b|\bmaster(?:s)? of technology\b", "M.Tech"),
        (r"\bb\.?s\.?\b|\bbachelor(?:s)? of science\b", "B.S."),
        (r"\bb\.?e\.?\b|\bbachelor(?:s)? of engineering\b", "B.E."),
        (r"\bb\.?tech\b|\bbachelor(?:s)? of technology\b", "B.Tech"),
        (r"\bb\.?c\.?a\.?\b", "BCA"),
        (r"\bb\.?c\.?s\.?\b|\bbachelor(?:s)? of computer\b", "B.CS"),
    ]
    degree = "Not specified"
    for pattern, label in degree_patterns:
        if re.search(pattern, text, re.I):
            degree = label
            break

    # Try to find institution name near keywords
    institution = ""
    match = re.search(
        r"(?:university|college|institute|school)\s+of\s+([A-Z][a-zA-Z\s]+)",
        text,
    )
    if match:
        institution = match.group(0).strip()

    return {"degree": degree, "institution": institution}


# ─── public API ──────────────────────────────────────────────────────────────

def parse_resume(file_bytes: bytes, filename: str) -> dict:
    """
    Full parsing pipeline for a single resume file.

    Returns
    -------
    {
        "name"       : str,
        "email"      : str,
        "phone"      : str,
        "skills"     : list[str],
        "education"  : dict,
        "experience" : float,
        "cgpa"       : float,
        "raw_text"   : str,
    }
    """
    raw_text = extract_text_from_upload(file_bytes, filename)

    return {
        "name"      : extract_name(raw_text),
        "email"     : extract_email(raw_text),
        "phone"     : extract_phone(raw_text),
        "skills"    : extract_skills(raw_text),
        "education" : extract_education(raw_text),
        "experience": extract_experience(raw_text),
        "cgpa"      : extract_cgpa(raw_text),
        "raw_text"  : raw_text,
    }
