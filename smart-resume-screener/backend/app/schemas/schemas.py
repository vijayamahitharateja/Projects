from pydantic import BaseModel, Field
from typing import Optional
from datetime import datetime


# ==========================================
# Job Description Schemas
# ==========================================

class JobBase(BaseModel):
    title: str = Field(..., description="Job role title e.g. Senior Backend Engineer")
    company: Optional[str] = Field("Internal Org", description="Hiring company name")
    department: Optional[str] = Field("Engineering", description="Department/Team")
    location: Optional[str] = Field("Remote / Hybrid", description="Work location")
    experience_level: Optional[str] = Field("Mid-Senior", description="Experience level")
    min_years_experience: Optional[float] = Field(0.0, ge=0.0, description="Minimum years of experience")
    description: str = Field(..., description="Full job description")
    requirements: Optional[str] = Field("", description="Key requirements & qualifications")
    key_skills: Optional[list[str]] = Field(default_factory=list, description="Target technical & domain skills")


class JobCreate(JobBase):
    pass


class JobResponse(JobBase):
    id: int
    is_active: bool
    created_at: datetime
    updated_at: Optional[datetime] = None
    total_candidates_screened: Optional[int] = 0

    class Config:
        from_attributes = True


# ==========================================
# Resume Extracted Entities Schemas
# ==========================================

class WorkExperienceItem(BaseModel):
    role: str = Field(..., description="Job title / role")
    company: str = Field(..., description="Company name")
    duration: Optional[str] = Field("", description="e.g. 2021 - Present or 2 years")
    highlights: Optional[list[str]] = Field(default_factory=list, description="Key achievements & tech used")


class EducationItem(BaseModel):
    degree: str = Field(..., description="e.g. B.S. in Computer Science")
    institution: str = Field(..., description="University / College / School")
    year: Optional[str] = Field("", description="Graduation year")
    gpa_or_honors: Optional[str] = Field("", description="GPA or academic honors")


class ExtractedResumeData(BaseModel):
    candidate_name: str = Field(..., description="Full name of the candidate")
    email: Optional[str] = Field(None, description="Contact email address")
    phone: Optional[str] = Field(None, description="Phone number")
    location: Optional[str] = Field(None, description="City, State or Country")
    linkedin_url: Optional[str] = Field(None, description="LinkedIn profile URL")
    github_url: Optional[str] = Field(None, description="GitHub / Portfolio URL")
    summary: Optional[str] = Field("", description="Executive summary / objective")
    total_experience_years: float = Field(0.0, ge=0.0, description="Estimated total professional experience in years")
    technical_skills: list[str] = Field(default_factory=list, description="Programming languages, frameworks, databases, cloud")
    soft_skills: list[str] = Field(default_factory=list, description="Communication, leadership, collaboration, problem solving")
    tools_and_frameworks: list[str] = Field(default_factory=list, description="Developer tools, CI/CD, platforms, libraries")
    work_experience: list[WorkExperienceItem] = Field(default_factory=list, description="List of work experiences")
    education: list[EducationItem] = Field(default_factory=list, description="List of degrees & education")
    certifications: list[str] = Field(default_factory=list, description="Industry certifications or licenses")


# ==========================================
# Resume Database Schemas
# ==========================================

class ResumeResponse(BaseModel):
    id: int
    filename: str
    file_type: str
    candidate_name: Optional[str] = "Candidate"
    email: Optional[str] = None
    phone: Optional[str] = None
    location: Optional[str] = None
    summary: Optional[str] = None
    total_experience_years: float = 0.0
    technical_skills: list[str] = Field(default_factory=list)
    soft_skills: list[str] = Field(default_factory=list)
    tools_and_frameworks: list[str] = Field(default_factory=list)
    work_experience: list[dict] = Field(default_factory=list)
    education: list[dict] = Field(default_factory=list)
    certifications: list[str] = Field(default_factory=list)
    created_at: datetime

    class Config:
        from_attributes = True


class ResumeUploadResponse(BaseModel):
    message: str
    uploaded_count: int
    resumes: list[ResumeResponse]


# ==========================================
# LLM Matcher & Screening Output Schemas
# ==========================================

class LLMMatchEvaluation(BaseModel):
    overall_score: float = Field(..., ge=1.0, le=10.0, description="Overall fit score from 1.0 to 10.0")
    fit_tier: str = Field(..., description="'Strong Fit' (8.0-10.0), 'Moderate Fit' (5.0-7.9), or 'Low Fit' (1.0-4.9)")
    skill_match_score: float = Field(..., ge=1.0, le=10.0, description="Skill alignment score 1.0 to 10.0")
    experience_match_score: float = Field(..., ge=1.0, le=10.0, description="Experience relevance score 1.0 to 10.0")
    justification: str = Field(..., description="Comprehensive paragraph explaining why this score was assigned")
    matched_skills: list[str] = Field(default_factory=list, description="Skills present in resume that match the job description")
    missing_skills: list[str] = Field(default_factory=list, description="Required or desirable skills absent from the resume")
    strengths: list[str] = Field(default_factory=list, description="Key candidate strengths relevant to this role")
    gaps: list[str] = Field(default_factory=list, description="Key deficiencies or experience gaps for this role")
    suggested_interview_questions: list[str] = Field(
        default_factory=list,
        description="3-5 tailored interview questions to probe skill gaps and verify candidate claims"
    )
    is_shortlisted: bool = Field(..., description="Whether the candidate is recommended for recruiter interview")


class ScreenRequest(BaseModel):
    job_id: int
    resume_ids: Optional[list[int]] = Field(None, description="Optional list of specific resume IDs to screen. If omitted, screens all resumes.")


class ScreeningResultResponse(BaseModel):
    id: int
    job_id: int
    resume_id: int
    candidate_name: Optional[str] = "Candidate"
    email: Optional[str] = None
    overall_score: float
    fit_tier: str
    skill_match_score: float
    experience_match_score: float
    justification: str
    matched_skills: list[str] = Field(default_factory=list)
    missing_skills: list[str] = Field(default_factory=list)
    strengths: list[str] = Field(default_factory=list)
    gaps: list[str] = Field(default_factory=list)
    suggested_interview_questions: list[str] = Field(default_factory=list)
    is_shortlisted: bool
    screened_at: datetime
    
    # Nested resume info for convenience
    resume: Optional[ResumeResponse] = None

    class Config:
        from_attributes = True


class LeaderboardResponse(BaseModel):
    job_id: int
    job_title: str
    total_screened: int
    shortlisted_count: int
    results: list[ScreeningResultResponse]
