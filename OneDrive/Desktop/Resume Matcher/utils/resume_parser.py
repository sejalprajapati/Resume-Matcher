
import re
from io import BytesIO

from PyPDF2 import PdfReader
from docx import Document


def extract_text(file, filename):
    extension = filename.lower().rsplit(".", 1)[-1]
    file_bytes = file.read()

    if extension == "pdf":
        reader = PdfReader(BytesIO(file_bytes))
        text = "\n".join(
            page.extract_text() or "" for page in reader.pages
        )

    elif extension == "docx":
        document = Document(BytesIO(file_bytes))
        text = "\n".join(
            paragraph.text for paragraph in document.paragraphs
        )

    elif extension == "txt":
        text = file_bytes.decode("utf-8", errors="ignore")

    else:
        raise ValueError("Unsupported file format")

    if not text.strip():
        raise ValueError("No readable text found in resume")

    return text


def extract_email(text):
    match = re.search(
        r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}",
        text
    )
    return match.group(0) if match else "Not found"


def extract_phone(text):
    match = re.search(
        r"(?<!\d)(?:\+?\d{1,3}[- ]?)?[6-9]\d{9}(?!\d)",
        text
    )
    return match.group(0) if match else "Not found"


def extract_name(text):
    lines = [
        line.strip()
        for line in text.splitlines()
        if line.strip()
    ]

    for line in lines[:8]:
        if (
            len(line) <= 60
            and not re.search(r"[@\d]", line)
            and not any(
                word in line.lower()
                for word in [
                    "resume", "curriculum vitae",
                    "profile", "summary", "contact"
                ]
            )
        ):
            return line

    return "Candidate"


def extract_experience(text):
    patterns = [
        r"(\d+(?:\.\d+)?)\+?\s*years?\s+(?:of\s+)?experience",
        r"experience\s*[:\-]?\s*(\d+(?:\.\d+)?)\s*years?"
    ]

    for pattern in patterns:
        match = re.search(pattern, text, re.IGNORECASE)

        if match:
            return float(match.group(1))

    return 0.0


def extract_candidate_details(text):
    return {
        "name": extract_name(text),
        "email": extract_email(text),
        "phone": extract_phone(text),
        "experience": extract_experience(text)
    }
