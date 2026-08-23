import datetime
import json
from sqlalchemy import (
    Column,
    Integer,
    String,
    Float,
    Text,
    DateTime,
    Boolean,
    ForeignKey,
)
from sqlalchemy.orm import relationship
from backend.app.db.database import Base


class JobPosting(Base):
    __tablename__ = "job_postings"

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    title = Column(String(255), nullable=False, index=True)
    company = Column(String(255), default="Internal / Hiring Org")
    department = Column(String(255), nullable=True)
    location = Column(String(255), nullable=True, default="Remote / Hybrid")
    experience_level = Column(String(100), nullable=True, default="Mid-Senior")
    min_years_experience = Column(Float, nullable=True, default=0.0)
    description = Column(Text, nullable=False)
    requirements = Column(Text, nullable=True)
    _key_skills = Column("key_skills", Text, default="[]")
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.datetime.utcnow, onupdate=datetime.datetime.utcnow)

    # Relationships
    screening_results = relationship("ScreeningResult", back_populates="job", cascade="all, delete-orphan")

    @property
    def key_skills(self) -> list[str]:
        if not self._key_skills:
            return []
        try:
            return json.loads(self._key_skills)
        except Exception:
            return [s.strip() for s in self._key_skills.split(",") if s.strip()]

    @key_skills.setter
    def key_skills(self, value: list[str] | str):
        if isinstance(value, list):
            self._key_skills = json.dumps(value)
        elif isinstance(value, str):
            self._key_skills = json.dumps([s.strip() for s in value.split(",") if s.strip()])
        else:
            self._key_skills = "[]"


class Resume(Base):
    __tablename__ = "resumes"

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    filename = Column(String(255), nullable=False)
    file_path = Column(String(500), nullable=True)
    file_type = Column(String(50), default="pdf")
    raw_text = Column(Text, nullable=False)
    
    # Extracted Candidate Entities
    candidate_name = Column(String(255), nullable=True, index=True)
    email = Column(String(255), nullable=True, index=True)
    phone = Column(String(100), nullable=True)
    location = Column(String(255), nullable=True)
    linkedin_url = Column(String(300), nullable=True)
    github_url = Column(String(300), nullable=True)
    summary = Column(Text, nullable=True)
    total_experience_years = Column(Float, default=0.0)
    
    # JSON structured data
    _technical_skills = Column("technical_skills", Text, default="[]")
    _soft_skills = Column("soft_skills", Text, default="[]")
    _tools_and_frameworks = Column("tools_and_frameworks", Text, default="[]")
    _work_experience = Column("work_experience", Text, default="[]")
    _education = Column("education", Text, default="[]")
    _certifications = Column("certifications", Text, default="[]")
    
    created_at = Column(DateTime, default=datetime.datetime.utcnow)

    # Relationships
    screening_results = relationship("ScreeningResult", back_populates="resume", cascade="all, delete-orphan")

    # Helper getters/setters for JSON fields
    @property
    def technical_skills(self) -> list[str]:
        try:
            return json.loads(self._technical_skills) if self._technical_skills else []
        except Exception:
            return []

    @technical_skills.setter
    def technical_skills(self, val: list[str]):
        self._technical_skills = json.dumps(val or [])

    @property
    def soft_skills(self) -> list[str]:
        try:
            return json.loads(self._soft_skills) if self._soft_skills else []
        except Exception:
            return []

    @soft_skills.setter
    def soft_skills(self, val: list[str]):
        self._soft_skills = json.dumps(val or [])

    @property
    def tools_and_frameworks(self) -> list[str]:
        try:
            return json.loads(self._tools_and_frameworks) if self._tools_and_frameworks else []
        except Exception:
            return []

    @tools_and_frameworks.setter
    def tools_and_frameworks(self, val: list[str]):
        self._tools_and_frameworks = json.dumps(val or [])

    @property
    def work_experience(self) -> list[dict]:
        try:
            return json.loads(self._work_experience) if self._work_experience else []
        except Exception:
            return []

    @work_experience.setter
    def work_experience(self, val: list[dict]):
        self._work_experience = json.dumps(val or [])

    @property
    def education(self) -> list[dict]:
        try:
            return json.loads(self._education) if self._education else []
        except Exception:
            return []

    @education.setter
    def education(self, val: list[dict]):
        self._education = json.dumps(val or [])

    @property
    def certifications(self) -> list[str]:
        try:
            return json.loads(self._certifications) if self._certifications else []
        except Exception:
            return []

    @certifications.setter
    def certifications(self, val: list[str]):
        self._certifications = json.dumps(val or [])


class ScreeningResult(Base):
    __tablename__ = "screening_results"

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    job_id = Column(Integer, ForeignKey("job_postings.id", ondelete="CASCADE"), nullable=False, index=True)
    resume_id = Column(Integer, ForeignKey("resumes.id", ondelete="CASCADE"), nullable=False, index=True)
    
    # Match Evaluation
    overall_score = Column(Float, nullable=False, index=True)  # Scale 1.0 - 10.0
    fit_tier = Column(String(50), nullable=False, default="Moderate Fit")  # Strong Fit, Moderate Fit, Low Fit
    skill_match_score = Column(Float, default=0.0)  # Scale 1.0 - 10.0
    experience_match_score = Column(Float, default=0.0)  # Scale 1.0 - 10.0
    
    justification = Column(Text, nullable=False)
    
    # Detailed arrays
    _matched_skills = Column("matched_skills", Text, default="[]")
    _missing_skills = Column("missing_skills", Text, default="[]")
    _strengths = Column("strengths", Text, default="[]")
    _gaps = Column("gaps", Text, default="[]")
    _suggested_interview_questions = Column("suggested_interview_questions", Text, default="[]")
    
    is_shortlisted = Column(Boolean, default=False, index=True)
    screened_at = Column(DateTime, default=datetime.datetime.utcnow)

    # Relationships
    job = relationship("JobPosting", back_populates="screening_results")
    resume = relationship("Resume", back_populates="screening_results")

    @property
    def matched_skills(self) -> list[str]:
        try:
            return json.loads(self._matched_skills) if self._matched_skills else []
        except Exception:
            return []

    @matched_skills.setter
    def matched_skills(self, val: list[str]):
        self._matched_skills = json.dumps(val or [])

    @property
    def missing_skills(self) -> list[str]:
        try:
            return json.loads(self._missing_skills) if self._missing_skills else []
        except Exception:
            return []

    @missing_skills.setter
    def missing_skills(self, val: list[str]):
        self._missing_skills = json.dumps(val or [])

    @property
    def strengths(self) -> list[str]:
        try:
            return json.loads(self._strengths) if self._strengths else []
        except Exception:
            return []

    @strengths.setter
    def strengths(self, val: list[str]):
        self._strengths = json.dumps(val or [])

    @property
    def gaps(self) -> list[str]:
        try:
            return json.loads(self._gaps) if self._gaps else []
        except Exception:
            return []

    @gaps.setter
    def gaps(self, val: list[str]):
        self._gaps = json.dumps(val or [])

    @property
    def suggested_interview_questions(self) -> list[str]:
        try:
            return json.loads(self._suggested_interview_questions) if self._suggested_interview_questions else []
        except Exception:
            return []

    @suggested_interview_questions.setter
    def suggested_interview_questions(self, val: list[str]):
        self._suggested_interview_questions = json.dumps(val or [])
