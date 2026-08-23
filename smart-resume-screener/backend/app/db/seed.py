import os
from pathlib import Path
from sqlalchemy.orm import Session
from backend.app.config import BASE_DIR
from backend.app.db.models import JobPosting, Resume, ScreeningResult
from backend.app.parser.pdf_parser import extract_text_from_file
from backend.app.llm.extractor import extract_resume_entities
from backend.app.llm.matcher import match_resume_to_job

SAMPLE_DIR = BASE_DIR / "sample_data"


def seed_sample_database(db: Session, force_refresh: bool = False) -> dict:
    """
    Populates or refreshes the database with sample jobs, resumes, and screening results.
    """
    if force_refresh:
        db.query(ScreeningResult).delete()
        db.query(Resume).delete()
        db.query(JobPosting).delete()
        db.commit()

    # 1. Check if jobs exist
    existing_jobs = db.query(JobPosting).count()
    if existing_jobs == 0:
        # Senior Backend Engineer
        backend_job = JobPosting(
            title="Senior Backend Engineer",
            company="CloudScale Systems",
            department="Core Infrastructure & Cloud Systems",
            location="Remote (US / Global)",
            experience_level="Senior (5+ years)",
            min_years_experience=5.0,
            description="We are seeking an experienced Senior Backend Engineer to architect, build, and scale our high-throughput distributed microservices. You will lead technical design, optimize database performance, and drive reliability and observability across cloud infrastructure.",
            requirements="5+ years backend software engineering. Deep mastery of Python (FastAPI/SQLAlchemy) and SQL (PostgreSQL). Hands-on experience with Docker, Kubernetes, and AWS. Proven track record of high-concurrency distributed systems."
        )
        backend_job.key_skills = ["Python", "FastAPI", "PostgreSQL", "Redis", "Docker", "Kubernetes", "AWS", "Microservices"]
        db.add(backend_job)

        # AI / ML Engineer
        aiml_job = JobPosting(
            title="AI / Machine Learning Engineer",
            company="SynthAI Labs",
            department="Applied AI & Foundation Models",
            location="San Francisco, CA / Hybrid",
            experience_level="Mid-Senior (3-6 years)",
            min_years_experience=3.5,
            description="We are looking for an AI/ML Engineer to build next-generation Generative AI applications, fine-tune open-weights models, and productionize retrieval-augmented generation (RAG) pipelines at scale.",
            requirements="3+ years in ML, NLP or GenAI. Strong proficiency in Python, PyTorch, Gemini API, LangChain, vector databases (Pinecone, ChromaDB), and Docker."
        )
        aiml_job.key_skills = ["Python", "PyTorch", "LLM", "LangChain", "Gemini API", "Pinecone", "Vector Databases", "Docker", "FastAPI"]
        db.add(aiml_job)

        # Full Stack React & Python Developer
        fullstack_job = JobPosting(
            title="Full Stack React & Python Developer",
            company="NexaTech Innovations",
            department="Product Engineering",
            location="Austin, TX / Remote",
            experience_level="Mid-Level (3-5 years)",
            min_years_experience=3.0,
            description="Join our product squad to build intuitive web interfaces and high-performance backend microservices. You will own features end-to-end from database schema design to responsive React components.",
            requirements="3+ years full stack web development experience. Strong knowledge of React, TypeScript, Tailwind CSS, Python FastAPI, PostgreSQL, and REST APIs."
        )
        fullstack_job.key_skills = ["React", "TypeScript", "Python", "FastAPI", "Tailwind CSS", "PostgreSQL", "REST APIs", "Docker"]
        db.add(fullstack_job)

        db.commit()

    # 2. Check or refresh resumes
    resumes_dir = SAMPLE_DIR / "resumes"
    if resumes_dir.exists():
        existing_resumes = db.query(Resume).all()
        existing_filenames = {r.filename: r for r in existing_resumes}

        for file_path in resumes_dir.glob("*.txt"):
            filename = file_path.name
            raw_text = file_path.read_text(encoding="utf-8")
            extracted = extract_resume_entities(raw_text, filename=filename)
            
            if filename in existing_filenames:
                # Update existing record with accurate name & experience
                r = existing_filenames[filename]
                r.candidate_name = extracted.candidate_name
                r.email = extracted.email
                r.phone = extracted.phone
                r.location = extracted.location
                r.summary = extracted.summary
                r.total_experience_years = extracted.total_experience_years
                r.technical_skills = extracted.technical_skills
                r.soft_skills = extracted.soft_skills
                r.tools_and_frameworks = extracted.tools_and_frameworks
                r.work_experience = [item.model_dump() if hasattr(item, "model_dump") else item.dict() for item in extracted.work_experience]
                r.education = [item.model_dump() if hasattr(item, "model_dump") else item.dict() for item in extracted.education]
                r.certifications = extracted.certifications
            else:
                db_resume = Resume(
                    filename=filename,
                    file_type="txt",
                    raw_text=raw_text,
                    candidate_name=extracted.candidate_name,
                    email=extracted.email,
                    phone=extracted.phone,
                    location=extracted.location,
                    linkedin_url=extracted.linkedin_url,
                    github_url=extracted.github_url,
                    summary=extracted.summary,
                    total_experience_years=extracted.total_experience_years
                )
                db_resume.technical_skills = extracted.technical_skills
                db_resume.soft_skills = extracted.soft_skills
                db_resume.tools_and_frameworks = extracted.tools_and_frameworks
                db_resume.work_experience = [item.model_dump() if hasattr(item, "model_dump") else item.dict() for item in extracted.work_experience]
                db_resume.education = [item.model_dump() if hasattr(item, "model_dump") else item.dict() for item in extracted.education]
                db_resume.certifications = extracted.certifications
                db.add(db_resume)

        db.commit()

    # 3. Perform screening update for all jobs
    all_jobs = db.query(JobPosting).all()
    all_resumes = db.query(Resume).all()
    
    screenings_created = 0
    for job in all_jobs:
        job_dict = {
            "id": job.id,
            "title": job.title,
            "department": job.department,
            "description": job.description,
            "requirements": job.requirements,
            "min_years_experience": job.min_years_experience,
            "key_skills": job.key_skills
        }
        for resume in all_resumes:
            resume_dict = {
                "candidate_name": resume.candidate_name,
                "summary": resume.summary,
                "total_experience_years": resume.total_experience_years,
                "technical_skills": resume.technical_skills,
                "soft_skills": resume.soft_skills,
                "tools_and_frameworks": resume.tools_and_frameworks,
                "work_experience": resume.work_experience,
                "education": resume.education,
                "raw_text": resume.raw_text
            }
            match_eval = match_resume_to_job(job_dict, resume_dict)

            existing = db.query(ScreeningResult).filter(
                ScreeningResult.job_id == job.id,
                ScreeningResult.resume_id == resume.id
            ).first()

            if existing:
                existing.overall_score = match_eval.overall_score
                existing.fit_tier = match_eval.fit_tier
                existing.skill_match_score = match_eval.skill_match_score
                existing.experience_match_score = match_eval.experience_match_score
                existing.justification = match_eval.justification
                existing.matched_skills = match_eval.matched_skills
                existing.missing_skills = match_eval.missing_skills
                existing.strengths = match_eval.strengths
                existing.gaps = match_eval.gaps
                existing.suggested_interview_questions = match_eval.suggested_interview_questions
                existing.is_shortlisted = match_eval.is_shortlisted
            else:
                db_res = ScreeningResult(
                    job_id=job.id,
                    resume_id=resume.id,
                    overall_score=match_eval.overall_score,
                    fit_tier=match_eval.fit_tier,
                    skill_match_score=match_eval.skill_match_score,
                    experience_match_score=match_eval.experience_match_score,
                    justification=match_eval.justification,
                    is_shortlisted=match_eval.is_shortlisted
                )
                db_res.matched_skills = match_eval.matched_skills
                db_res.missing_skills = match_eval.missing_skills
                db_res.strengths = match_eval.strengths
                db_res.gaps = match_eval.gaps
                db_res.suggested_interview_questions = match_eval.suggested_interview_questions
                db.add(db_res)
                screenings_created += 1
                
    db.commit()
    
    return {
        "message": "Sample database successfully populated & updated.",
        "jobs_count": db.query(JobPosting).count(),
        "resumes_count": db.query(Resume).count(),
        "screenings_count": db.query(ScreeningResult).count(),
        "new_screenings_created": screenings_created
    }
