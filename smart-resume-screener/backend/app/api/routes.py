import csv
import io
import json
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, Form, Query, Response
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session
from sqlalchemy import desc

from backend.app.config import settings
from backend.app.db.database import get_db
from backend.app.db.models import JobPosting, Resume, ScreeningResult
from backend.app.schemas.schemas import (
    JobCreate,
    JobResponse,
    ResumeResponse,
    ResumeUploadResponse,
    ScreenRequest,
    ScreeningResultResponse,
    LeaderboardResponse,
)
from backend.app.parser.pdf_parser import extract_text_from_file
from backend.app.llm.extractor import extract_resume_entities
from backend.app.llm.matcher import match_resume_to_job
from backend.app.llm.client import is_llm_available, set_gemini_api_key
from backend.app.db.seed import seed_sample_database

router = APIRouter()


# ============================================================================
# Seeding & Settings Endpoints
# ============================================================================

@router.post("/seed-samples", tags=["System"])
def seed_samples_endpoint(db: Session = Depends(get_db)):
    """Populates the database with sample jobs, resumes, and screening results for quick testing."""
    return seed_sample_database(db)


@router.post("/settings/api-key", tags=["System"])
def update_api_key_endpoint(payload: dict):
    """Dynamically set the Gemini API Key from the frontend UI."""
    api_key = payload.get("api_key", "").strip()
    set_gemini_api_key(api_key)
    return {
        "success": True,
        "llm_configured": is_llm_available(),
        "model": settings.GEMINI_MODEL,
        "message": "Gemini API Key updated successfully." if is_llm_available() else "API Key cleared. Using offline NLP heuristics."
    }



# ============================================================================
# Health & Status Endpoint
# ============================================================================

@router.get("/health", tags=["System"])
def health_check(db: Session = Depends(get_db)):
    total_jobs = db.query(JobPosting).count()
    total_resumes = db.query(Resume).count()
    total_screenings = db.query(ScreeningResult).count()
    
    return {
        "status": "healthy",
        "app_name": settings.APP_NAME,
        "version": settings.APP_VERSION,
        "llm_configured": is_llm_available(),
        "model": settings.GEMINI_MODEL,
        "database_stats": {
            "jobs_count": total_jobs,
            "resumes_count": total_resumes,
            "screenings_count": total_screenings
        }
    }


# ============================================================================
# Job Descriptions Endpoints
# ============================================================================

@router.post("/jobs", response_model=JobResponse, tags=["Jobs"])
def create_job(job_in: JobCreate, db: Session = Depends(get_db)):
    """Create a new job description."""
    db_job = JobPosting(
        title=job_in.title,
        company=job_in.company or "Internal Org",
        department=job_in.department,
        location=job_in.location,
        experience_level=job_in.experience_level,
        min_years_experience=job_in.min_years_experience or 0.0,
        description=job_in.description,
        requirements=job_in.requirements or "",
    )
    db_job.key_skills = job_in.key_skills or []
    
    db.add(db_job)
    db.commit()
    db.refresh(db_job)
    return db_job


@router.get("/jobs", response_model=list[JobResponse], tags=["Jobs"])
def list_jobs(db: Session = Depends(get_db)):
    """List all job postings with counts of screened candidates."""
    jobs = db.query(JobPosting).order_by(desc(JobPosting.created_at)).all()
    results = []
    for job in jobs:
        count = db.query(ScreeningResult).filter(ScreeningResult.job_id == job.id).count()
        job_data = JobResponse(
            id=job.id,
            title=job.title,
            company=job.company,
            department=job.department,
            location=job.location,
            experience_level=job.experience_level,
            min_years_experience=job.min_years_experience,
            description=job.description,
            requirements=job.requirements,
            key_skills=job.key_skills,
            is_active=job.is_active,
            created_at=job.created_at,
            updated_at=job.updated_at,
            total_candidates_screened=count
        )
        results.append(job_data)
    return results


@router.get("/jobs/{job_id}", response_model=JobResponse, tags=["Jobs"])
def get_job(job_id: int, db: Session = Depends(get_db)):
    """Retrieve specific job description by ID."""
    job = db.query(JobPosting).filter(JobPosting.id == job_id).first()
    if not job:
        raise HTTPException(status_code=404, detail=f"Job with ID {job_id} not found.")
    
    count = db.query(ScreeningResult).filter(ScreeningResult.job_id == job.id).count()
    return JobResponse(
        id=job.id,
        title=job.title,
        company=job.company,
        department=job.department,
        location=job.location,
        experience_level=job.experience_level,
        min_years_experience=job.min_years_experience,
        description=job.description,
        requirements=job.requirements,
        key_skills=job.key_skills,
        is_active=job.is_active,
        created_at=job.created_at,
        updated_at=job.updated_at,
        total_candidates_screened=count
    )


@router.delete("/jobs/{job_id}", tags=["Jobs"])
def delete_job(job_id: int, db: Session = Depends(get_db)):
    """Delete a job posting and associated screening results."""
    job = db.query(JobPosting).filter(JobPosting.id == job_id).first()
    if not job:
        raise HTTPException(status_code=404, detail="Job not found.")
    db.delete(job)
    db.commit()
    return {"message": f"Job {job_id} successfully deleted."}


# ============================================================================
# Resumes Ingestion & Extraction Endpoints
# ============================================================================

@router.post("/resumes/upload", response_model=ResumeUploadResponse, tags=["Resumes"])
async def upload_resumes(
    files: list[UploadFile] = File(...),
    db: Session = Depends(get_db)
):
    """
    Upload one or more resume documents (PDF, TXT, DOCX),
    parse text, extract structured entities with AI, and persist.
    """
    saved_resumes = []
    
    for file in files:
        contents = await file.read()
        if len(contents) > settings.MAX_UPLOAD_SIZE:
            raise HTTPException(status_code=400, detail=f"File {file.filename} exceeds maximum size of 10MB.")
        
        # 1. Parse text from document
        raw_text = extract_text_from_file(file.filename, contents)
        if not raw_text or len(raw_text.strip()) < 20:
            raw_text = f"Candidate Resume ({file.filename}) - No legible text extracted."
            
        # 2. Extract structured entities via LLM
        extracted = extract_resume_entities(raw_text, filename=file.filename)
        
        # 3. Save to database
        db_resume = Resume(
            filename=file.filename,
            file_type=file.filename.split(".")[-1].lower() if "." in file.filename else "unknown",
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
        db.refresh(db_resume)
        
        saved_resumes.append(ResumeResponse(
            id=db_resume.id,
            filename=db_resume.filename,
            file_type=db_resume.file_type,
            candidate_name=db_resume.candidate_name,
            email=db_resume.email,
            phone=db_resume.phone,
            location=db_resume.location,
            summary=db_resume.summary,
            total_experience_years=db_resume.total_experience_years,
            technical_skills=db_resume.technical_skills,
            soft_skills=db_resume.soft_skills,
            tools_and_frameworks=db_resume.tools_and_frameworks,
            work_experience=db_resume.work_experience,
            education=db_resume.education,
            certifications=db_resume.certifications,
            created_at=db_resume.created_at
        ))
        
    return ResumeUploadResponse(
        message=f"Successfully ingested and parsed {len(saved_resumes)} resume(s).",
        uploaded_count=len(saved_resumes),
        resumes=saved_resumes
    )


@router.post("/resumes/raw-text", response_model=ResumeResponse, tags=["Resumes"])
def ingest_raw_text_resume(
    candidate_name: str = Form("Candidate"),
    filename: str = Form("pasted_resume.txt"),
    raw_text: str = Form(...),
    db: Session = Depends(get_db)
):
    """Ingest a resume by directly providing raw pasted text."""
    if not raw_text.strip():
        raise HTTPException(status_code=400, detail="Resume text cannot be empty.")
        
    extracted = extract_resume_entities(raw_text, filename=filename)
    if candidate_name != "Candidate" and candidate_name:
        extracted.candidate_name = candidate_name
        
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
    db.refresh(db_resume)
    
    return ResumeResponse(
        id=db_resume.id,
        filename=db_resume.filename,
        file_type=db_resume.file_type,
        candidate_name=db_resume.candidate_name,
        email=db_resume.email,
        phone=db_resume.phone,
        location=db_resume.location,
        summary=db_resume.summary,
        total_experience_years=db_resume.total_experience_years,
        technical_skills=db_resume.technical_skills,
        soft_skills=db_resume.soft_skills,
        tools_and_frameworks=db_resume.tools_and_frameworks,
        work_experience=db_resume.work_experience,
        education=db_resume.education,
        certifications=db_resume.certifications,
        created_at=db_resume.created_at
    )


@router.get("/resumes", response_model=list[ResumeResponse], tags=["Resumes"])
def list_resumes(db: Session = Depends(get_db)):
    """List all parsed resumes in the database."""
    resumes = db.query(Resume).order_by(desc(Resume.created_at)).all()
    out = []
    for r in resumes:
        out.append(ResumeResponse(
            id=r.id,
            filename=r.filename,
            file_type=r.file_type,
            candidate_name=r.candidate_name,
            email=r.email,
            phone=r.phone,
            location=r.location,
            summary=r.summary,
            total_experience_years=r.total_experience_years,
            technical_skills=r.technical_skills,
            soft_skills=r.soft_skills,
            tools_and_frameworks=r.tools_and_frameworks,
            work_experience=r.work_experience,
            education=r.education,
            certifications=r.certifications,
            created_at=r.created_at
        ))
    return out


@router.delete("/resumes/{resume_id}", tags=["Resumes"])
def delete_resume(resume_id: int, db: Session = Depends(get_db)):
    """Delete a resume and its screening results."""
    res = db.query(Resume).filter(Resume.id == resume_id).first()
    if not res:
        raise HTTPException(status_code=404, detail="Resume not found.")
    db.delete(res)
    db.commit()
    return {"message": f"Resume {resume_id} deleted."}


# ============================================================================
# LLM Semantic Screening & Matching Endpoints
# ============================================================================

@router.post("/screen", response_model=list[ScreeningResultResponse], tags=["Screening"])
def screen_candidates(payload: ScreenRequest, db: Session = Depends(get_db)):
    """
    Run semantic matching and 1-10 scoring for candidate resumes against
    a selected job description using LLM evaluation.
    """
    # 1. Fetch Job
    job = db.query(JobPosting).filter(JobPosting.id == payload.job_id).first()
    if not job:
        raise HTTPException(status_code=404, detail=f"Job {payload.job_id} not found.")
    
    # 2. Fetch Resumes
    query = db.query(Resume)
    if payload.resume_ids:
        query = query.filter(Resume.id.in_(payload.resume_ids))
    resumes = query.all()
    
    if not resumes:
        raise HTTPException(status_code=400, detail="No resumes available to screen.")
        
    job_dict = {
        "id": job.id,
        "title": job.title,
        "department": job.department,
        "description": job.description,
        "requirements": job.requirements,
        "min_years_experience": job.min_years_experience,
        "key_skills": job.key_skills
    }
    
    screening_outputs = []
    
    for resume in resumes:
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
        
        # Execute LLM Semantic Match
        match_eval = match_resume_to_job(job_dict, resume_dict)
        
        # Check if existing result exists to update, else create new
        existing_result = db.query(ScreeningResult).filter(
            ScreeningResult.job_id == job.id,
            ScreeningResult.resume_id == resume.id
        ).first()
        
        if existing_result:
            existing_result.overall_score = match_eval.overall_score
            existing_result.fit_tier = match_eval.fit_tier
            existing_result.skill_match_score = match_eval.skill_match_score
            existing_result.experience_match_score = match_eval.experience_match_score
            existing_result.justification = match_eval.justification
            existing_result.matched_skills = match_eval.matched_skills
            existing_result.missing_skills = match_eval.missing_skills
            existing_result.strengths = match_eval.strengths
            existing_result.gaps = match_eval.gaps
            existing_result.suggested_interview_questions = match_eval.suggested_interview_questions
            existing_result.is_shortlisted = match_eval.is_shortlisted
            db_res = existing_result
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
            
        db.commit()
        db.refresh(db_res)
        
        resume_resp = ResumeResponse(
            id=resume.id,
            filename=resume.filename,
            file_type=resume.file_type,
            candidate_name=resume.candidate_name,
            email=resume.email,
            phone=resume.phone,
            location=resume.location,
            summary=resume.summary,
            total_experience_years=resume.total_experience_years,
            technical_skills=resume.technical_skills,
            soft_skills=resume.soft_skills,
            tools_and_frameworks=resume.tools_and_frameworks,
            work_experience=resume.work_experience,
            education=resume.education,
            certifications=resume.certifications,
            created_at=resume.created_at
        )
        
        screening_outputs.append(ScreeningResultResponse(
            id=db_res.id,
            job_id=db_res.job_id,
            resume_id=db_res.resume_id,
            candidate_name=resume.candidate_name,
            email=resume.email,
            overall_score=db_res.overall_score,
            fit_tier=db_res.fit_tier,
            skill_match_score=db_res.skill_match_score,
            experience_match_score=db_res.experience_match_score,
            justification=db_res.justification,
            matched_skills=db_res.matched_skills,
            missing_skills=db_res.missing_skills,
            strengths=db_res.strengths,
            gaps=db_res.gaps,
            suggested_interview_questions=db_res.suggested_interview_questions,
            is_shortlisted=db_res.is_shortlisted,
            screened_at=db_res.screened_at,
            resume=resume_resp
        ))
        
    return screening_outputs


@router.get("/screen/job/{job_id}", response_model=LeaderboardResponse, tags=["Screening"])
def get_job_screening_leaderboard(
    job_id: int,
    fit_tier: Optional[str] = None,
    shortlisted_only: bool = False,
    min_score: Optional[float] = None,
    db: Session = Depends(get_db)
):
    """
    Retrieve ranked leaderboard of candidate screening results for a specific job.
    Includes candidate score breakdown, justification, strengths, and gap highlights.
    """
    job = db.query(JobPosting).filter(JobPosting.id == job_id).first()
    if not job:
        raise HTTPException(status_code=404, detail="Job not found.")
        
    query = db.query(ScreeningResult).filter(ScreeningResult.job_id == job_id)
    
    if fit_tier:
        query = query.filter(ScreeningResult.fit_tier == fit_tier)
    if shortlisted_only:
        query = query.filter(ScreeningResult.is_shortlisted == True)
    if min_score is not None:
        query = query.filter(ScreeningResult.overall_score >= min_score)
        
    results = query.order_by(desc(ScreeningResult.overall_score)).all()
    
    shortlisted_total = db.query(ScreeningResult).filter(
        ScreeningResult.job_id == job_id,
        ScreeningResult.is_shortlisted == True
    ).count()
    
    out_results = []
    for res in results:
        r = res.resume
        resume_resp = ResumeResponse(
            id=r.id,
            filename=r.filename,
            file_type=r.file_type,
            candidate_name=r.candidate_name,
            email=r.email,
            phone=r.phone,
            location=r.location,
            summary=r.summary,
            total_experience_years=r.total_experience_years,
            technical_skills=r.technical_skills,
            soft_skills=r.soft_skills,
            tools_and_frameworks=r.tools_and_frameworks,
            work_experience=r.work_experience,
            education=r.education,
            certifications=r.certifications,
            created_at=r.created_at
        ) if r else None
        
        out_results.append(ScreeningResultResponse(
            id=res.id,
            job_id=res.job_id,
            resume_id=res.resume_id,
            candidate_name=r.candidate_name if r else "Candidate",
            email=r.email if r else None,
            overall_score=res.overall_score,
            fit_tier=res.fit_tier,
            skill_match_score=res.skill_match_score,
            experience_match_score=res.experience_match_score,
            justification=res.justification,
            matched_skills=res.matched_skills,
            missing_skills=res.missing_skills,
            strengths=res.strengths,
            gaps=res.gaps,
            suggested_interview_questions=res.suggested_interview_questions,
            is_shortlisted=res.is_shortlisted,
            screened_at=res.screened_at,
            resume=resume_resp
        ))
        
    return LeaderboardResponse(
        job_id=job.id,
        job_title=job.title,
        total_screened=len(out_results),
        shortlisted_count=shortlisted_total,
        results=out_results
    )


# ============================================================================
# Export Endpoints (CSV & JSON)
# ============================================================================

@router.get("/export/{job_id}/csv", tags=["Export"])
def export_results_csv(job_id: int, db: Session = Depends(get_db)):
    """Export screening leaderboard to a downloadable CSV file."""
    job = db.query(JobPosting).filter(JobPosting.id == job_id).first()
    if not job:
        raise HTTPException(status_code=404, detail="Job not found.")
        
    results = db.query(ScreeningResult).filter(
        ScreeningResult.job_id == job_id
    ).order_by(desc(ScreeningResult.overall_score)).all()
    
    output = io.StringIO()
    writer = csv.writer(output)
    
    # Header
    writer.writerow([
        "Rank", "Candidate Name", "Email", "Fit Score (1-10)", "Fit Tier",
        "Skill Score", "Experience Score", "Shortlisted", "Matched Skills",
        "Missing Skills", "Strengths", "Gaps", "Executive Justification"
    ])
    
    for idx, res in enumerate(results, start=1):
        r = res.resume
        writer.writerow([
            idx,
            r.candidate_name if r else "Candidate",
            r.email if r else "",
            f"{res.overall_score:.1f}",
            res.fit_tier,
            f"{res.skill_match_score:.1f}",
            f"{res.experience_match_score:.1f}",
            "YES" if res.is_shortlisted else "NO",
            "; ".join(res.matched_skills),
            "; ".join(res.missing_skills),
            " | ".join(res.strengths),
            " | ".join(res.gaps),
            res.justification
        ])
        
    output.seek(0)
    filename = f"screening_report_job_{job_id}_{job.title.lower().replace(' ', '_')}.csv"
    
    return StreamingResponse(
        iter([output.getvalue()]),
        media_type="text/csv",
        headers={"Content-Disposition": f"attachment; filename={filename}"}
    )


@router.get("/export/{job_id}/json", tags=["Export"])
def export_results_json(job_id: int, db: Session = Depends(get_db)):
    """Export screening leaderboard as structured JSON."""
    job = db.query(JobPosting).filter(JobPosting.id == job_id).first()
    if not job:
        raise HTTPException(status_code=404, detail="Job not found.")
        
    results = db.query(ScreeningResult).filter(
        ScreeningResult.job_id == job_id
    ).order_by(desc(ScreeningResult.overall_score)).all()
    
    export_payload = {
        "job": {
            "id": job.id,
            "title": job.title,
            "company": job.company,
            "department": job.department,
            "min_years_experience": job.min_years_experience,
            "key_skills": job.key_skills,
            "description": job.description,
            "requirements": job.requirements
        },
        "total_screened": len(results),
        "shortlisted_count": sum(1 for r in results if r.is_shortlisted),
        "candidates": [
            {
                "rank": idx + 1,
                "candidate_name": res.resume.candidate_name if res.resume else "Candidate",
                "email": res.resume.email if res.resume else None,
                "overall_score": res.overall_score,
                "fit_tier": res.fit_tier,
                "skill_match_score": res.skill_match_score,
                "experience_match_score": res.experience_match_score,
                "is_shortlisted": res.is_shortlisted,
                "matched_skills": res.matched_skills,
                "missing_skills": res.missing_skills,
                "strengths": res.strengths,
                "gaps": res.gaps,
                "justification": res.justification,
                "suggested_interview_questions": res.suggested_interview_questions,
                "screened_at": res.screened_at.isoformat() if res.screened_at else None
            }
            for idx, res in enumerate(results)
        ]
    }
    
    return Response(
        content=json.dumps(export_payload, indent=2),
        media_type="application/json",
        headers={"Content-Disposition": f"attachment; filename=screening_job_{job_id}.json"}
    )
