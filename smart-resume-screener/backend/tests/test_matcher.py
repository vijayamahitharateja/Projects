import pytest
from backend.app.llm.matcher import match_with_heuristics, match_resume_to_job
from backend.app.llm.extractor import (
    extract_with_heuristics,
    extract_explicit_experience_years,
    calculate_work_history_experience
)


def test_explicit_experience_extraction():
    text1 = "Senior Backend Engineer with 6+ years of experience in distributed systems."
    assert extract_explicit_experience_years(text1) == 6.0

    text2 = "Frontend Engineer with 5 years experience in React and TypeScript."
    assert extract_explicit_experience_years(text2) == 5.0

    text3 = "AI Researcher with 4.5 years of experience in PyTorch."
    assert extract_explicit_experience_years(text3) == 4.5

    text4 = "Junior Developer with 1 year of professional experience."
    assert extract_explicit_experience_years(text4) == 1.0


def test_work_history_experience_calculation_ignores_college():
    resume_text = """John Doe
john@example.com

EDUCATION
Bachelor of Science in Computer Science | 2012 - 2016

PROFESSIONAL EXPERIENCE
Software Engineer | Alpha Corp | 2021 - 2024
• Built backend microservices in Python.
"""
    # Should NOT compute 2024 - 2012 = 12 years because 2012-2016 was college!
    calculated_exp = calculate_work_history_experience(resume_text)
    assert calculated_exp <= 4.0


def test_heuristic_extractor():
    raw_resume = """Alex Chen
Email: alex.chen@example.com | Phone: +1 (555) 123-4567
PROFESSIONAL SUMMARY
Senior Backend Engineer with 6+ years of experience in Python, FastAPI, Docker, Kubernetes, and AWS.

EXPERIENCE
Lead Backend Engineer | Tech Corp | Jan 2022 - Present
• Built scalable APIs in Python and FastAPI.
• Managed Kubernetes clusters on AWS.

Senior Developer | Old Corp | 2018 - 2021
• Developed REST APIs.

EDUCATION
Bachelor of Science in Computer Science | Stanford University | 2014 - 2018
"""
    extracted = extract_with_heuristics(raw_resume, filename="alex_chen_senior_backend.txt")
    assert extracted.candidate_name == "Alex Chen"
    assert extracted.email == "alex.chen@example.com"
    assert "Python" in extracted.technical_skills
    assert "FastAPI" in extracted.technical_skills
    assert extracted.total_experience_years == 6.0


def test_matcher_scoring_bounds_and_structure():
    job = {
        "title": "Senior Backend Engineer",
        "department": "Engineering",
        "description": "Looking for a Senior Backend Engineer proficient in Python, FastAPI, and Docker.",
        "requirements": "5+ years backend experience, Python mastery, AWS, Docker.",
        "min_years_experience": 5.0,
        "key_skills": ["Python", "FastAPI", "Docker", "AWS", "PostgreSQL"]
    }
    
    resume = {
        "candidate_name": "Alex Chen",
        "summary": "Senior Backend Engineer with 6 years in Python, FastAPI, Docker, and AWS.",
        "total_experience_years": 6.0,
        "technical_skills": ["Python", "FastAPI", "Docker", "AWS", "PostgreSQL", "Redis"],
        "soft_skills": ["Problem Solving", "Leadership"],
        "tools_and_frameworks": ["Git", "Docker"],
        "work_experience": [{"role": "Backend Engineer", "company": "CloudScale", "duration": "6 years"}],
        "education": [{"degree": "B.S. CS", "institution": "UW"}],
        "raw_text": "Alex Chen with 6+ years of experience in Python FastAPI Docker AWS PostgreSQL"
    }
    
    result = match_with_heuristics(job, resume)
    
    # Assert score bounds
    assert 1.0 <= result.overall_score <= 10.0
    assert 1.0 <= result.skill_match_score <= 10.0
    assert 1.0 <= result.experience_match_score <= 10.0
    assert result.overall_score >= 8.0  # Strong match
    assert result.fit_tier == "Strong Fit"
    assert result.is_shortlisted is True
    assert len(result.justification) > 20
    assert len(result.matched_skills) >= 3
    assert len(result.strengths) >= 1
    assert len(result.suggested_interview_questions) >= 1
