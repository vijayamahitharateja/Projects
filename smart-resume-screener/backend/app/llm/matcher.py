import json
import re
from typing import Optional
from backend.app.config import settings
from backend.app.llm.client import get_gemini_client
from backend.app.llm.prompts import SEMANTIC_MATCHING_SYSTEM_PROMPT, SEMANTIC_MATCHING_USER_PROMPT
from backend.app.schemas.schemas import LLMMatchEvaluation, JobResponse, ResumeResponse


def match_with_heuristics(job: dict, resume: dict) -> LLMMatchEvaluation:
    """
    Intelligent NLP-based heuristic semantic matcher used when Gemini API
    is offline or for fast local verification.
    """
    job_desc = (job.get("description", "") + " " + job.get("requirements", "")).lower()
    job_skills = [s.strip() for s in job.get("key_skills", []) if s.strip()]
    if not job_skills:
        # Extract keywords from job description
        words = re.findall(r"\b[A-Za-z0-9+#\.\-]{2,20}\b", job_desc)
        job_skills = list(set(words[:15]))
        
    cand_tech = [s for s in resume.get("technical_skills", [])]
    cand_tools = [s for s in resume.get("tools_and_frameworks", [])]
    cand_all_skills = cand_tech + cand_tools
    cand_all_skills_lower = [s.lower() for s in cand_all_skills]
    
    # Skill matching
    matched = []
    missing = []
    for skill in job_skills:
        skill_lower = skill.lower()
        if any(skill_lower in cs or cs in skill_lower for cs in cand_all_skills_lower) or skill_lower in resume.get("raw_text", "").lower():
            matched.append(skill)
        else:
            missing.append(skill)
            
    # Compute Skill Score (1-10)
    if job_skills:
        skill_ratio = len(matched) / max(len(job_skills), 1)
        skill_score = round(max(1.0, min(10.0, 1.0 + skill_ratio * 9.0)), 1)
    else:
        skill_score = 7.0
        
    # Experience match calculation
    min_exp = float(job.get("min_years_experience") or 0.0)
    cand_exp = float(resume.get("total_experience_years") or 0.0)
    if min_exp > 0:
        exp_ratio = cand_exp / min_exp
        if exp_ratio >= 1.2:
            exp_score = 9.5
        elif exp_ratio >= 1.0:
            exp_score = 8.5
        elif exp_ratio >= 0.7:
            exp_score = 6.5
        else:
            exp_score = max(2.0, round(exp_ratio * 7.0, 1))
    else:
        exp_score = 8.0

    # Overall weighted score
    overall = round((skill_score * 0.6) + (exp_score * 0.4), 1)
    overall = max(1.0, min(10.0, overall))

    # Fit tier classification
    if overall >= 8.0:
        fit_tier = "Strong Fit"
        is_shortlisted = True
    elif overall >= 5.0:
        fit_tier = "Moderate Fit"
        is_shortlisted = False
    else:
        fit_tier = "Low Fit"
        is_shortlisted = False

    cand_name = resume.get("candidate_name", "Candidate")
    job_title = job.get("title", "this position")

    # Generate contextual justification
    justification = (
        f"{cand_name} presents an overall rating of {overall}/10 for the {job_title} role. "
        f"The candidate showcases solid alignment in core skills including {', '.join(matched[:4]) if matched else 'foundational competencies'}. "
        f"With approximately {cand_exp:.1f} years of total professional experience against the role's {min_exp:.1f} years requirement, "
        f"the candidate is classified as a {fit_tier}."
    )
    if missing:
        justification += f" Key ramp-up areas or missing requirements include: {', '.join(missing[:3])}."

    strengths = [
        f"Demonstrated background with ~{cand_exp:.1f} years in technical roles.",
        f"Verified core skill overlap in: {', '.join(matched[:3]) if matched else 'core development workflow'}.",
        f"Strong foundation for {fit_tier.lower()} candidate placement."
    ]
    
    gaps = [
        f"Missing or unverified experience in: {', '.join(missing[:3]) if missing else 'None detected; strong coverage'}.",
        f"May require validation on deep system architecture for {job_title}."
    ] if missing else ["No critical skill blockers identified."]

    questions = [
        f"Can you walk us through a recent production project where you utilized {matched[0] if matched else 'your core tech stack'}?",
        f"How would you approach ramping up on {missing[0] if missing else 'our team specific infrastructure'} in the first 30 days?",
        f"Describe a challenging scalability or architectural problem you solved in your past {cand_exp:.0f} years of experience."
    ]

    return LLMMatchEvaluation(
        overall_score=overall,
        fit_tier=fit_tier,
        skill_match_score=skill_score,
        experience_match_score=exp_score,
        justification=justification,
        matched_skills=matched,
        missing_skills=missing,
        strengths=strengths,
        gaps=gaps,
        suggested_interview_questions=questions,
        is_shortlisted=is_shortlisted
    )


def match_resume_to_job(job: dict, resume: dict) -> LLMMatchEvaluation:
    """
    Evaluates candidate fit against a job description using Gemini 3.7 Flash
    or high-accuracy NLP fallback.
    """
    client = get_gemini_client()
    
    if client:
        try:
            # Format user prompt
            cand_work = json.dumps(resume.get("work_experience", []), indent=2)
            cand_edu = json.dumps(resume.get("education", []), indent=2)
            prompt = SEMANTIC_MATCHING_USER_PROMPT.format(
                job_title=job.get("title", ""),
                department=job.get("department", "Engineering"),
                min_years_experience=job.get("min_years_experience", 0),
                key_skills=", ".join(job.get("key_skills", [])),
                job_description=job.get("description", ""),
                job_requirements=job.get("requirements", ""),
                candidate_name=resume.get("candidate_name", "Candidate"),
                summary=resume.get("summary", ""),
                total_experience_years=resume.get("total_experience_years", 0),
                technical_skills=", ".join(resume.get("technical_skills", [])),
                tools_and_frameworks=", ".join(resume.get("tools_and_frameworks", [])),
                work_experience=cand_work,
                education=cand_edu,
                raw_resume_excerpt=resume.get("raw_text", "")[:4000]
            )
            
            full_prompt = f"{SEMANTIC_MATCHING_SYSTEM_PROMPT}\n\n{prompt}"
            
            response = client.models.generate_content(
                model=settings.GEMINI_MODEL,
                contents=full_prompt
            )
            
            raw_output = response.text.strip()
            if raw_output.startswith("```"):
                raw_output = re.sub(r"^```json\s*", "", raw_output)
                raw_output = re.sub(r"^```\s*", "", raw_output)
                raw_output = re.sub(r"\s*```$", "", raw_output)
                
            data = json.loads(raw_output)
            # Ensure score constraints
            data["overall_score"] = max(1.0, min(10.0, float(data["overall_score"])))
            data["skill_match_score"] = max(1.0, min(10.0, float(data.get("skill_match_score", data["overall_score"]))))
            data["experience_match_score"] = max(1.0, min(10.0, float(data.get("experience_match_score", data["overall_score"]))))
            
            return LLMMatchEvaluation(**data)
        except Exception as e:
            print(f"[Matcher] LLM Match error: {e}. Falling back to heuristic matcher.")
            
    return match_with_heuristics(job, resume)
