import io
import re
import zlib
from pathlib import Path
from typing import Optional

DISALLOWED_NAME_WORDS = {
    "resume", "curriculum", "vitae", "cv", "profile", "summary", "professional",
    "experience", "work", "history", "education", "skills", "technical", "contact",
    "page", "developer", "engineer", "scientist", "manager", "architect", "lead",
    "senior", "junior", "intern", "objective", "projects", "certifications", "about",
    "portfolio", "github", "linkedin", "email", "phone", "address", "details",
    "personal", "information", "candidate", "applicant", "job", "career", "declaration",
    "overview", "role", "title", "department", "company", "date", "year", "month"
}


def clean_extracted_text(text: str) -> str:
    """Cleans and standardizes extracted resume text."""
    if not text:
        return ""
    
    # Replace non-breaking spaces, zero-width spaces, exotic quotes, hyphens, and bullet points
    text = text.replace("\u00a0", " ").replace("\u200b", "").replace("\ufeff", "")
    text = text.replace("\u2013", "-").replace("\u2014", "-")
    text = text.replace("\u2018", "'").replace("\u2019", "'").replace("\u201c", '"').replace("\u201d", '"')
    text = text.replace("\u2022", "•").replace("\u25cf", "•").replace("\u25aa", "•").replace("\uf0a7", "•")
    
    # Replace carriage returns and form feeds
    text = text.replace("\r\n", "\n").replace("\r", "\n").replace("\x0c", "\n")
    
    # Remove null bytes and non-printable control characters (except newline, tab)
    text = re.sub(r"[\x00-\x08\x0b\x0e-\x1f\x7f]", "", text)
    
    # Collapse 3+ empty lines to 2
    text = re.sub(r"\n{3,}", "\n\n", text)
    
    # Strip trailing whitespace on each line
    lines = [line.strip() for line in text.split("\n")]
    return "\n".join(lines).strip()


def extract_email_from_text(text: str) -> Optional[str]:
    """
    Ultra-resilient email extractor supporting:
    - Standard RFC emails (e.g. user@domain.com, user.name+tag@sub.domain.co.in)
    - Prefixes (Email:, E-mail:, Mail:, mailto:, Contact:)
    - Kerned / Spaced PDF text (e.g. 'user . name @ domain . com' or 'user @ domain.com')
    - Obfuscated emails (e.g. 'user [at] domain [dot] com' or 'user(at)domain.com')
    - Clean strip of unicode artifacts, brackets, parentheses, and punctuation
    """
    if not text:
        return None

    # Remove zero-width spaces and normalize non-breaking spaces
    clean_text = text.replace("\u200b", "").replace("\ufeff", "").replace("\u00a0", " ")

    # 1. Look for explicit mailto: or email: prefixes
    explicit_match = re.search(
        r"(?:mailto:|email\s*[:\-=]|e-mail\s*[:\-=]|mail\s*[:\-=]|contact\s*[:\-=])\s*([a-zA-Z0-9_.+-]+(?:\s*[\._+-]\s*[a-zA-Z0-9_.+-]+)*\s*@\s*[a-zA-Z0-9-]+(?:\s*\.\s*[a-zA-Z0-9-]+)+)",
        clean_text,
        re.IGNORECASE
    )
    if explicit_match:
        raw_val = explicit_match.group(1)
        cleaned = re.sub(r"\s+", "", raw_val).strip(" .,;:|/\()[]{}<>\"'")
        if "@" in cleaned and "." in cleaned.split("@")[-1]:
            return cleaned

    # 2. Standard email address match with broad boundary handling
    standard_matches = re.findall(
        r"[a-zA-Z0-9_.+-]+@[a-zA-Z0-9-]+\.[a-zA-Z0-9-.]+",
        clean_text
    )
    for match in standard_matches:
        cand_email = match.strip(" .,;:|/\()[]{}<>\"'")
        domain_part = cand_email.split("@")[-1]
        # Ignore image filenames like icon@2x.png
        if cand_email.lower().endswith((".png", ".jpg", ".jpeg", ".gif", ".webp", ".svg")):
            continue
        if "." in domain_part and len(domain_part.split(".")[-1]) >= 2:
            return cand_email

    # 3. Spaced-out / kerned letters from PDF rendering (e.g. "user . name @ domain . com" or "user @ domain.com")
    spaced_matches = re.findall(
        r"([A-Za-z0-9._%+-]+(?:\s*[\._%+-]\s*[A-Za-z0-9._%+-]+)*)\s*(?:@|\[at\]|\(at\)|\uff20)\s*([A-Za-z0-9-]+(?:\s*\.\s*[A-Za-z0-9-]+)+)",
        clean_text,
        re.IGNORECASE
    )
    for local_p, domain_p in spaced_matches:
        local_part = re.sub(r"\s+", "", local_p)
        domain_part = re.sub(r"\s+", "", domain_p)
        cand_email = f"{local_part}@{domain_part}".strip(" .,;:|/\()[]{}<>\"'")
        if cand_email.lower().endswith((".png", ".jpg", ".jpeg", ".gif")):
            continue
        if "." in domain_part and len(domain_part.split(".")[-1]) >= 2:
            return cand_email

    # 4. Obfuscated format: e.g. "user [at] domain [dot] com" or "user(at)domain.com"
    obf_match = re.search(
        r"([A-Za-z0-9._%+-]+)\s*(?:\[at\]|\(at\)|\sat\s)\s*([A-Za-z0-9-]+)\s*(?:\[dot\]|\(dot\)|\.|\sdot\s)\s*([A-Za-z]{2,10})",
        clean_text,
        re.IGNORECASE
    )
    if obf_match:
        return f"{obf_match.group(1)}@{obf_match.group(2)}.{obf_match.group(3)}".lower()

    return None


def extract_email_from_bytes(file_bytes: bytes) -> Optional[str]:
    """
    Direct binary scanner that finds email addresses inside raw PDF byte streams,
    compressed/uncompressed objects, and dictionary headers.
    """
    if not file_bytes:
        return None

    # Try UTF-8 and Latin-1 decodes
    for enc in ["utf-8", "latin-1"]:
        try:
            decoded = file_bytes.decode(enc, errors="ignore")
            found = extract_email_from_text(decoded)
            if found:
                return found
        except Exception:
            continue

    # Search raw bytes regex
    raw_matches = re.findall(b"[a-zA-Z0-9_.+-]+@[a-zA-Z0-9-]+\\.[a-zA-Z0-9-.]+", file_bytes)
    for rm in raw_matches:
        try:
            cand = rm.decode("ascii", errors="ignore").strip(" .,;:|/\()[]{}<>\"'")
            if "." in cand.split("@")[-1] and len(cand.split("@")[-1].split(".")[-1]) >= 2:
                if not cand.lower().endswith((".png", ".jpg", ".jpeg", ".gif")):
                    return cand
        except Exception:
            continue

    return None


def extract_text_from_pdf(file_bytes: bytes) -> str:
    """
    Multi-engine robust PDF text extraction.
    Tries pdfplumber -> pdfminer -> pypdf -> raw stream decode + annotation hyper-links.
    """
    combined_text = ""
    extracted_annotations = []

    # Check for direct email in raw bytes first to preserve it
    binary_email = extract_email_from_bytes(file_bytes)
    if binary_email:
        extracted_annotations.append(f"Email: {binary_email}")

    # Engine 1: pdfplumber (High fidelity for complex layouts and columned resumes)
    try:
        import pdfplumber
        with pdfplumber.open(io.BytesIO(file_bytes)) as pdf:
            pages_text = []
            for page in pdf.pages:
                txt = page.extract_text(layout=True) or page.extract_text()
                if txt:
                    pages_text.append(txt)
                # Check hyperlinks for mailto: or urls
                if hasattr(page, "hyperlinks"):
                    for link in page.hyperlinks:
                        uri = str(link.get("uri", ""))
                        if "mailto:" in uri.lower():
                            mail = uri.split("mailto:")[-1].split("?")[0].strip()
                            if mail and "@" in mail:
                                extracted_annotations.append(f"Email: {mail}")
            if pages_text:
                combined_text = "\n\n".join(pages_text)
    except Exception as e:
        print(f"[Parser] pdfplumber engine note: {e}")

    # Engine 2: pdfminer.six (Excellent for font-mapped CID and stream text)
    if len(combined_text.strip()) < 40:
        try:
            from pdfminer.high_level import extract_text as pdfminer_extract
            txt = pdfminer_extract(io.BytesIO(file_bytes))
            if txt and len(txt.strip()) > len(combined_text.strip()):
                combined_text = txt
        except Exception as e:
            print(f"[Parser] pdfminer engine note: {e}")

    # Engine 3: pypdf (Standard page stream extractor + Link Annotations)
    if len(combined_text.strip()) < 40:
        try:
            from pypdf import PdfReader
            reader = PdfReader(io.BytesIO(file_bytes))
            pages_text = []
            for page in reader.pages:
                txt = page.extract_text()
                if txt:
                    pages_text.append(txt)
                # Extract annotations
                if "/Annots" in page:
                    for annot in page["/Annots"]:
                        try:
                            annot_obj = annot.get_object()
                            if "/A" in annot_obj and "/URI" in annot_obj["/A"]:
                                uri = str(annot_obj["/A"]["/URI"])
                                if "mailto:" in uri.lower():
                                    mail = uri.split("mailto:")[-1].split("?")[0].strip()
                                    if mail and "@" in mail:
                                        extracted_annotations.append(f"Email: {mail}")
                        except Exception:
                            pass
            if pages_text:
                candidate_pypdf = "\n\n".join(pages_text)
                if len(candidate_pypdf.strip()) > len(combined_text.strip()):
                    combined_text = candidate_pypdf
        except Exception as e:
            print(f"[Parser] pypdf engine note: {e}")

    # Engine 4: Fallback raw stream regex decode
    if len(combined_text.strip()) < 40:
        try:
            raw_decoded = file_bytes.decode("latin-1", errors="ignore")
            text_chunks = re.findall(r"\(([^\(\)\\]{2,100})\)\s*T[jJ]", raw_decoded)
            if text_chunks:
                candidate_raw = " ".join(text_chunks)
                if len(candidate_raw.strip()) > len(combined_text.strip()):
                    combined_text = candidate_raw
        except Exception:
            pass

    # Append any annotations found at the top
    if extracted_annotations:
        combined_text = "\n".join(set(extracted_annotations)) + "\n\n" + combined_text

    return clean_extracted_text(combined_text)


def extract_text_from_file(filename: str, file_bytes: bytes) -> str:
    """Extracts plain text from various file formats (.pdf, .txt, .md, .docx)."""
    ext = Path(filename).suffix.lower()
    
    if ext == ".pdf":
        return extract_text_from_pdf(file_bytes)
    elif ext in [".txt", ".md", ".log", ".rst", ".json"]:
        try:
            text = file_bytes.decode("utf-8")
        except UnicodeDecodeError:
            text = file_bytes.decode("latin-1", errors="replace")
        return clean_extracted_text(text)
    elif ext in [".docx", ".doc"]:
        try:
            import docx
            doc = docx.Document(io.BytesIO(file_bytes))
            full_text = [p.text for p in doc.paragraphs if p.text]
            return clean_extracted_text("\n".join(full_text))
        except Exception as e:
            print(f"[Parser] docx extraction error: {e}")
            return clean_extracted_text(file_bytes.decode("utf-8", errors="replace"))
    else:
        return clean_extracted_text(file_bytes.decode("utf-8", errors="replace"))


def split_camel_case(s: str) -> str:
    """Splits CamelCase words e.g. 'VijayKumar' -> 'Vijay Kumar'."""
    return re.sub(r"([a-z])([A-Z])", r"\1 \2", s)


def extract_name_from_filename(filename: str) -> Optional[str]:
    """Infers candidate name from filename."""
    if not filename:
        return None
    stem = Path(filename).stem
    stem = split_camel_case(stem)
    cleaned = re.sub(r"[_\-\.\(\)\d]+", " ", stem)
    words = cleaned.split()
    
    name_words = []
    for w in words:
        w_lower = w.lower()
        if w_lower in DISALLOWED_NAME_WORDS or w_lower in {
            "dev", "fullstack", "frontend", "backend", "ai", "ml", "data", "software",
            "latest", "updated", "final", "doc", "v1", "v2", "copy", "official"
        }:
            continue
        if re.match(r"^[A-Za-z]{2,25}$", w):
            name_words.append(w.capitalize())
            
    if 2 <= len(name_words) <= 4:
        return " ".join(name_words)
    elif len(name_words) == 1 and len(name_words[0]) >= 3:
        return name_words[0]
    return None


def extract_name_from_email(email: str) -> Optional[str]:
    """Infers candidate name from email."""
    if not email:
        return None
    prefix = email.split("@")[0]
    prefix = re.sub(r"\d+", "", prefix)
    prefix = re.sub(r"[\._\+](dev|ui|ai|ml|backend|frontend|code|work|jobs|official|pro)", "", prefix, flags=re.IGNORECASE)
    parts = re.split(r"[\._\-]", prefix)
    name_parts = [p.capitalize() for p in parts if len(p) >= 2 and p.lower() not in DISALLOWED_NAME_WORDS]
    if 2 <= len(name_parts) <= 3:
        return " ".join(name_parts)
    return None


def parse_document_text(text: str, filename: str = "", raw_bytes: bytes = None) -> dict:
    """
    Intelligent NLP-based analysis of text to detect contact info,
    emails, phone numbers, and accurately isolate the candidate's real name.
    """
    found_email = extract_email_from_text(text)
    if not found_email and raw_bytes:
        found_email = extract_email_from_bytes(raw_bytes)
    if not found_email and filename:
        found_email = extract_email_from_text(filename)
    
    phone_match = re.search(r"(\+?\d{1,3}[-.\s]?)?\(?\d{3}\)?[-.\s]?\d{3}[-.\s]?\d{4}", text)
    linkedin_match = re.search(r"(https?://(?:www\.)?linkedin\.com/in/[\w-]+)", text, re.IGNORECASE)
    github_match = re.search(r"(https?://(?:www\.)?github\.com/[\w-]+)", text, re.IGNORECASE)
    
    found_phone = phone_match.group(0) if phone_match else None
    found_linkedin = linkedin_match.group(0) if linkedin_match else None
    found_github = github_match.group(0) if github_match else None

    # Check for explicit "Name: XYZ" in text
    explicit_name_match = re.search(r"(?:candidate\s+name|full\s+name|name)\s*[:\-]\s*([A-Za-z\s\.]{2,40})", text, re.IGNORECASE)
    if explicit_name_match:
        cand_candidate = explicit_name_match.group(1).strip()
        words = cand_candidate.split()
        if 1 <= len(words) <= 4 and not any(w.lower() in DISALLOWED_NAME_WORDS for w in words):
            return {
                "candidate_name": " ".join(w.capitalize() for w in words),
                "email": found_email,
                "phone": found_phone,
                "linkedin_url": found_linkedin,
                "github_url": found_github,
                "raw_text_length": len(text)
            }

    detected_name = None
    lines = [l.strip() for l in text.split("\n") if l.strip()][:12]

    for line in lines:
        clean_line = re.split(r"[\|\–\—\-,/]", line)[0].strip()
        if "@" in clean_line or "http" in clean_line or re.search(r"\d{3}", clean_line):
            continue
            
        words = clean_line.split()
        if not (1 <= len(words) <= 4):
            continue
            
        is_name_candidate = True
        for w in words:
            w_clean = re.sub(r"[^A-Za-z]", "", w)
            if not w_clean or w_clean.lower() in DISALLOWED_NAME_WORDS or len(w_clean) < 2:
                is_name_candidate = False
                break
            if not (w[0].isupper() or w.isupper()):
                is_name_candidate = False
                break
                
        if is_name_candidate:
            detected_name = " ".join(w.capitalize() for w in words)
            break

    # Fallback to filename
    if (not detected_name or detected_name == "Candidate") and filename:
        detected_name = extract_name_from_filename(filename)

    # Fallback to email
    if (not detected_name or detected_name == "Candidate") and found_email:
        detected_name = extract_name_from_email(found_email)

    if not detected_name:
        detected_name = "Candidate"

    return {
        "candidate_name": detected_name,
        "email": found_email,
        "phone": found_phone,
        "linkedin_url": found_linkedin,
        "github_url": found_github,
        "raw_text_length": len(text)
    }
