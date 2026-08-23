import json
import re
from typing import Optional
from backend.app.config import settings
from backend.app.llm.client import get_gemini_client
from backend.app.llm.prompts import RESUME_EXTRACTION_SYSTEM_PROMPT, RESUME_EXTRACTION_USER_PROMPT
from backend.app.schemas.schemas import ExtractedResumeData, WorkExperienceItem, EducationItem
from backend.app.parser.pdf_parser import parse_document_text, extract_name_from_filename, extract_name_from_email


# Comprehensive multi-domain skill dictionary
COMPREHENSIVE_SKILLS_DICT = [
    # Languages
    "Python", "Java", "C++", "C#", "C", "JavaScript", "TypeScript", "Go", "Golang", "Rust", "Kotlin", "Swift",
    "PHP", "Ruby", "Dart", "R", "Scala", "SQL", "HTML", "CSS", "HTML5", "CSS3", "Bash", "Shell", "PowerShell",
    # Frameworks & Libraries
    "FastAPI", "Django", "Flask", "Spring Boot", "Spring", "ASP.NET", ".NET Core", "React", "React.js", "React Native",
    "Next.js", "Vue", "Vue.js", "Angular", "Node.js", "Express", "Express.js", "NestJS", "Tailwind CSS", "Bootstrap",
    "Flutter", "Svelte", "jQuery", "Redux", "GraphQL", "REST APIs", "gRPC", "Microservices",
    # Databases & Caching
    "PostgreSQL", "MySQL", "MongoDB", "Redis", "Elasticsearch", "SQLite", "Oracle", "Cassandra", "DynamoDB",
    "Snowflake", "BigQuery", "Firebase", "Supabase", "MariaDB", "Neo4j",
    # Cloud, DevOps & Tools
    "AWS", "Amazon Web Services", "GCP", "Google Cloud", "Azure", "Docker", "Kubernetes", "Terraform", "Ansible",
    "CI/CD", "Git", "GitHub", "GitLab", "Bitbucket", "GitHub Actions", "Jenkins", "Helm", "Prometheus", "Grafana",
    "Linux", "Ubuntu", "Nginx", "Apache", "Kafka", "RabbitMQ", "Celery",
    # AI / ML / Data Science
    "Machine Learning", "Deep Learning", "Artificial Intelligence", "NLP", "LLM", "Generative AI", "PyTorch",
    "TensorFlow", "Keras", "Scikit-Learn", "Pandas", "NumPy", "OpenCV", "HuggingFace", "LangChain", "LlamaIndex",
    "Computer Vision", "Data Analysis", "Data Science", "Spark", "Airflow", "Tableau", "Power BI",
    # QA, Testing & Methodologies
    "PyTest", "Jest", "Cypress", "Selenium", "Postman", "JUnit", "Mocha", "Unit Testing", "TDD",
    "Agile", "Scrum", "Kanban", "Jira", "System Design", "UI/UX", "Figma"
]

COMMON_SOFT_SKILLS = [
    "Leadership", "Team Leadership", "Communication", "Problem Solving", "Collaboration",
    "Cross-functional Collaboration", "Critical Thinking", "Agile / Scrum", "Project Management",
    "Mentorship", "Time Management", "Adaptability", "Strategic Planning", "Client Relations"
]


def extract_explicit_experience_years(text: str) -> Optional[float]:
    """Extracts explicitly stated years of experience (e.g. '6+ years', '5 yrs', '4.5 years')."""
    patterns = [
        r'(?:with|have|has|over|around|about|approximately|\+)?\s*(\d+(?:\.\d+)?)\+?\s*(?:years?|yrs?)(?:\s+of)?\s+(?:professional\s+|hands-on\s+|work\s+|industry\s+|software\s+)?experience',
        r'experience\s*(?::|-)?\s*(\d+(?:\.\d+)?)\+?\s*(?:years?|yrs?)',
        r'(\d+(?:\.\d+)?)\+?\s*(?:years?|yrs?)\s+in\s+[A-Za-z\s]+(?:engineering|development|systems|analytics|science|design|operations)',
        r'(\d+(?:\.\d+)?)\+?\s*(?:years?|yrs?)\s+as\s+a\b'
    ]
    for pat in patterns:
        match = re.search(pat, text, re.IGNORECASE)
        if match:
            try:
                val = float(match.group(1))
                if 0.5 <= val <= 40:
                    return val
            except ValueError:
                continue
    return None


def calculate_work_history_experience(text: str) -> float:
    """Calculates total years of experience by scanning date ranges in the work history section."""
    exp_section = text
    exp_start = re.search(r"\b(PROFESSIONAL\s+EXPERIENCE|WORK\s+EXPERIENCE|EXPERIENCE|EMPLOYMENT\s+HISTORY|WORK\s+HISTORY)\b", text, re.IGNORECASE)
    edu_start = re.search(r"\b(EDUCATION|ACADEMIC\s+BACKGROUND|PROJECTS|CERTIFICATIONS)\b", text, re.IGNORECASE)
    
    if exp_start:
        start_idx = exp_start.start()
        end_idx = edu_start.start() if (edu_start and edu_start.start() > start_idx) else len(text)
        exp_section = text[start_idx:end_idx]

    date_matches = re.findall(
        r"(?:(?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)[a-z]*\.?\s*)?(\d{4})\s*(?:-|–|—|to)\s*(?:(?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)[a-z]*\.?\s*)?(Present|Current|Now|\d{4})",
        exp_section,
        re.IGNORECASE
    )

    if not date_matches:
        return 0.0

    current_year = 2026
    intervals = []
    
    for start_str, end_str in date_matches:
        try:
            start_yr = int(start_str)
            if start_yr < 1980 or start_yr > current_year:
                continue
            end_yr = current_year if end_str.lower() in ["present", "current", "now"] else int(end_str)
            if end_yr >= start_yr:
                dur = max(0.5, float(end_yr - start_yr))
                intervals.append(dur)
        except Exception:
            continue

    if intervals:
        return min(35.0, round(sum(intervals), 1))
    return 0.0


def extract_skills_from_text(text: str) -> tuple[list[str], list[str]]:
    """Extracts genuine technical and soft skills present in the resume text."""
    found_tech = []
    text_lower = text.lower()
    
    for skill in COMPREHENSIVE_SKILLS_DICT:
        # Match exact word boundaries
        pattern = r"(?:\b|_)" + re.escape(skill.lower()) + r"(?:\b|_)"
        if re.search(pattern, text_lower):
            found_tech.append(skill)
            
    found_soft = []
    for skill in COMMON_SOFT_SKILLS:
        pattern = r"\b" + re.escape(skill.lower()) + r"\b"
        if re.search(pattern, text_lower):
            found_soft.append(skill)
            
    # Also check if there is an explicit SKILLS section with comma-separated words
    skills_sec = re.search(r"\b(?:TECHNICAL\s+SKILLS|SKILLS|CORE\s+COMPETENCIES|TECHNOLOGIES)\b[:\s\n]+([^\n\r]+(?:\n[^\n\r]+){1,4})", text, re.IGNORECASE)
    if skills_sec:
        raw_skills = skills_sec.group(1)
        # Split by comma, bullet, pipe, or newline
        items = re.split(r"[,•\|\n\r;]", raw_skills)
        for item in items:
            item_clean = item.strip(" •-*:")
            # Clean up categories like "Languages:" or "Frameworks:"
            item_clean = re.sub(r"^[A-Za-z\s]+:\s*", "", item_clean).strip()
            if 2 <= len(item_clean) <= 25 and not any(w.lower() in item_clean.lower() for w in ["experience", "education", "project"]):
                if item_clean.title() not in found_tech and item_clean not in found_tech:
                    found_tech.append(item_clean)
                    
    return list(dict.fromkeys(found_tech)), list(dict.fromkeys(found_soft))


def extract_with_heuristics(text: str, filename: str = "", raw_bytes: bytes = None) -> ExtractedResumeData:
    """
    Intelligent NLP & regex heuristic fallback for extracting structured resume
    data when LLM API is unavailable or offline.
    """
    preliminary = parse_document_text(text, filename=filename, raw_bytes=raw_bytes)
    
    # Candidate Name resolution
    candidate_name = preliminary.get("candidate_name") or "Candidate"
    
    # Extract skills
    found_tech, found_soft = extract_skills_from_text(text)
    
    # Experience extraction
    explicit_exp = extract_explicit_experience_years(text)
    if explicit_exp is not None:
        total_exp = explicit_exp
    else:
        total_exp = calculate_work_history_experience(text)
            
    # Work Experience parse
    experience_items = []
    exp_matches = re.findall(
        r"([A-Z][A-Za-z0-9\s]{3,35})\s*\|\s*([A-Za-z0-9\s,]{3,35})\s*\|\s*([A-Za-z0-9\s\–\-]+)\n((?:[•\-\*].*\n?){1,6})",
        text
    )
    
    if exp_matches:
        for match in exp_matches[:4]:
            role, comp, dur, points = match
            highlights = [p.strip(" •-*").strip() for p in points.split("\n") if p.strip()]
            experience_items.append(WorkExperienceItem(
                role=role.strip(),
                company=comp.strip(),
                duration=dur.strip(),
                highlights=highlights[:4]
            ))
    elif total_exp > 0:
        experience_items.append(WorkExperienceItem(
            role="Professional / Technical Role",
            company="Industry Employment",
            duration=f"{total_exp:.1f} years",
            highlights=[f"Demonstrated proficiency in {', '.join(found_tech[:4]) if found_tech else 'core responsibilities'}"]
        ))
        
    # Education parse
    edu_items = []
    edu_match = re.search(
        r"(Bachelor|Master|Ph\.?D|B\.?S|M\.?S|B\.?E|B\.?Tech|M\.?Tech|Associate|Diploma)[^\n,]{0,60}(?:University|College|Institute)?[^\n]*",
        text,
        re.IGNORECASE
    )
    if edu_match:
        edu_items.append(EducationItem(
            degree=edu_match.group(0).strip(),
            institution="Accredited Institution",
            year=""
        ))

    # Executive summary
    if found_tech and total_exp > 0:
        summary = f"{candidate_name} is a professional with ~{total_exp:.1f} years of experience specializing in {', '.join(found_tech[:5])}."
    elif found_tech:
        summary = f"{candidate_name} is a candidate with verified skills in {', '.join(found_tech[:5])}."
    else:
        summary = f"Candidate profile for {candidate_name}."

    return ExtractedResumeData(
        candidate_name=candidate_name,
        email=preliminary.get("email"),
        phone=preliminary.get("phone"),
        location="United States / Remote",
        linkedin_url=preliminary.get("linkedin_url"),
        github_url=preliminary.get("github_url"),
        summary=summary,
        total_experience_years=total_exp,
        technical_skills=found_tech,
        soft_skills=found_soft,
        tools_and_frameworks=[s for s in found_tech if s in {"Git", "Docker", "Kubernetes", "Jira", "Postman", "Linux", "VS Code", "Figma"}],
        work_experience=experience_items,
        education=edu_items,
        certifications=[]
    )


def extract_resume_entities(raw_text: str, filename: str = "", raw_bytes: bytes = None) -> ExtractedResumeData:
    """
    Extracts structured entities from resume text using Gemini 3.7 Flash
    with post-processing validation and high-accuracy heuristic fallback.
    """
    client = get_gemini_client()
    
    if client:
        try:
            prompt = RESUME_EXTRACTION_USER_PROMPT.format(resume_text=raw_text[:12000])
            full_prompt = f"{RESUME_EXTRACTION_SYSTEM_PROMPT}\n\n{prompt}"
            
            response = client.models.generate_content(
                model=settings.GEMINI_MODEL,
                contents=full_prompt,
            )
            
            raw_output = response.text.strip()
            if raw_output.startswith("```"):
                raw_output = re.sub(r"^```json\s*", "", raw_output)
                raw_output = re.sub(r"^```\s*", "", raw_output)
                raw_output = re.sub(r"\s*```$", "", raw_output)
                
            data = json.loads(raw_output)
            
            # Post-processing validation for Candidate Name:
            extracted_name = data.get("candidate_name", "").strip()
            if not extracted_name or extracted_name.lower() in {"candidate", "resume", "curriculum vitae", "profile", "n/a", "unknown", "full name", "full personal human name"}:
                heuristics = parse_document_text(raw_text, filename=filename, raw_bytes=raw_bytes)
                data["candidate_name"] = heuristics.get("candidate_name") or "Candidate"
                
            # Post-processing validation for Experience Years:
            explicit_exp = extract_explicit_experience_years(raw_text)
            if explicit_exp is not None:
                data["total_experience_years"] = explicit_exp
            elif float(data.get("total_experience_years", 0)) <= 0:
                data["total_experience_years"] = calculate_work_history_experience(raw_text)
                
            # Post-processing validation for Email:
            extracted_email = data.get("email")
            if not extracted_email or "@" not in str(extracted_email):
                heuristics = parse_document_text(raw_text, filename=filename, raw_bytes=raw_bytes)
                if heuristics.get("email"):
                    data["email"] = heuristics["email"]

            # Post-processing validation for Phone:
            if not data.get("phone"):
                heuristics = parse_document_text(raw_text, filename=filename, raw_bytes=raw_bytes)
                if heuristics.get("phone"):
                    data["phone"] = heuristics["phone"]

            return ExtractedResumeData(**data)
        except Exception as e:
            print(f"[Extractor] LLM Extraction error: {e}. Falling back to heuristic extractor.")

    return extract_with_heuristics(raw_text, filename=filename, raw_bytes=raw_bytes)
