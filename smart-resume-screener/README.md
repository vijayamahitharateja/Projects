# Smart Resume Screener 🚀
### Intelligent Resume Parsing, Structured Entity Extraction & LLM-Powered Semantic Job Matching

[![CI Pipeline](https://github.com/example/smart-resume-screener/actions/workflows/ci.yml/badge.svg)](https://github.com/example/smart-resume-screener/actions)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.110+-009688.svg?logo=fastapi&logoColor=white)](https://fastapi.tiangolo.com)
[![Gemini](https://img.shields.io/badge/Gemini_3.7_Flash-Google_GenAI-4285F4.svg?logo=google&logoColor=white)](https://ai.google.dev/)
[![Docker](https://img.shields.io/badge/Docker-Ready-2496ED.svg?logo=docker&logoColor=white)](https://www.docker.com/)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)

---

## 📌 Executive Summary

**Smart Resume Screener** is an end-to-end recruitment intelligence platform designed to automate the screening and evaluation of job applicants. It ingests candidate resumes across multiple formats (PDF, TXT, DOCX), parses and normalizes the text, extracts structured entities (candidate contact info, technical/soft skills, timeline of work experiences, degrees), and executes deep semantic matching against job descriptions using **Google Gemini 3.7 Flash**.

Unlike keyword-matching ATS tools that reject strong candidates over missing buzzwords, Smart Resume Screener assesses **true semantic fit, transferable skills, experience depth, and qualification gaps**, outputting an objective **1.0 to 10.0 score** accompanied by comprehensive executive justifications and tailored interview questions.

---

## 🏗️ System Architecture

```mermaid
flowchart TD
    subgraph Client Layer
        A[Recruiter / Hiring Manager] -->|Upload Resumes PDF/TXT| B[Interactive Web Dashboard<br/>Vanilla JS / TailwindCSS]
        A -->|Define Job Requisition| B
    end

    subgraph FastAPI Application
        B -->|REST API Calls| C[API Router / FastAPIEngine]
        
        subgraph Ingestion & Parsing
            C --> D[PDF / Text Extractor<br/>pypdf / pdfplumber]
            D --> E[LLM Entity Extractor<br/>Gemini 3.7 Flash / Structured Pydantic]
        end

        subgraph Storage Layer
            E --> F[(SQLite Relational DB)]
            C --> F
        end

        subgraph Semantic Matcher
            C --> G[LLM Semantic Matching Engine<br/>Prompt Evaluation Rubric]
            F --> G
            G --> H[Candidate Fit Analytics<br/>1-10 Score, Strengths, Gaps, Questions]
            H --> F
        end
    end

    F -->|Ranked Leaderboard & Export| B
```

---

## ✨ Key Capabilities

1. **Multi-Format Document Parsing**: High-fidelity extraction from PDF, TXT, Markdown, and Word documents with text cleaning and encoding normalization.
2. **Structured Resume Extraction**: Employs structured output JSON schemas to extract:
   - Candidate Name, Email, Phone, Location, Portfolio/GitHub/LinkedIn URLs.
   - Categorized Technical Skills, Soft Skills, and Developer Tools.
   - Chronological Work Experience (Roles, Companies, Dates, Achievements).
   - Education Degrees, Institutions, and Graduating Years.
3. **Deep Semantic Matching Engine (1–10 Scale)**:
   - Evaluates multidimensional fit: Skill Alignment Score (1-10) and Experience Seniority Score (1-10).
   - Classifies candidates into tiers: `Strong Fit` (8.0–10.0), `Moderate Fit` (5.0–7.9), and `Low Fit` (1.0–4.9).
   - Generates actionable executive justifications.
4. **Actionable Hiring Intelligence**:
   - **Strengths Spotlight**: Pinpoints specific accomplishments aligning with the role.
   - **Skill Gap Detection**: Uncovers missing mandatory or desirable qualifications.
   - **Tailored AI Interview Questions**: Generates 3–5 targeted questions to probe identified gaps during interviews.
5. **Interactive Recruiter Dashboard**:
   - Live ranked candidate leaderboard with color-coded score indicators.
   - Instant search and multi-criteria filtering (Shortlisted, Strong, Moderate, Low Fit).
   - Candidate Deep Dive Modal with visual score bars and side-by-side comparison.
   - One-click CSV and JSON data export for hiring pipelines.
   - One-click "⚡ Load Sample Data" for instant live demonstrations.
6. **Graceful Offline Fallback**:
   - Features built-in heuristic NLP scoring so test suites and local demos work seamlessly even without an immediate API key.

---

## 🤖 LLM Prompt Engineering

### 1. Resume Entity Extraction Prompt

```markdown
System: You are an expert HR Technical Recruiter and Resume Parser AI.
Your task is to analyze the provided raw resume text and extract all relevant candidate 
data into a clean, structured JSON object conforming strictly to the requested schema.

User:
--- RAW RESUME START ---
{resume_text}
--- RAW RESUME END ---

Extract: candidate_name, email, phone, location, linkedin_url, github_url, 
summary, total_experience_years, technical_skills, soft_skills, tools_and_frameworks, 
work_experience [{role, company, duration, highlights}], education [{degree, institution, year}], certifications.
```

### 2. Semantic Matching & 1–10 Fit Evaluation Prompt

```markdown
System: You are a Principal Talent Acquisition Evaluator and Senior Engineering Hiring Manager AI.
Your objective is to thoroughly compare a candidate's resume against a Job Description (JD) 
and compute an objective match rating on a scale from 1.0 to 10.0 with deep justification.

Scoring Rubric:
- 9.0 - 10.0 (Exceptional Fit): Exceeds all mandatory & preferred qualifications; deep direct domain expertise.
- 8.0 - 8.9 (Strong Fit / Shortlist): Matches almost all core requirements and technologies; minimal ramp-up. Shortlisted!
- 6.5 - 7.9 (Moderate Fit): Relevant transferable skills and core tech, but has 1-2 notable gaps.
- 5.0 - 6.4 (Borderline Fit): Matches some secondary skills or basic tech stack, lacks key primary stack.
- 1.0 - 4.9 (Low Fit / Reject): Significant mismatch in core discipline or required experience.

User:
=== JOB DESCRIPTION ===
Title: {job_title} | Department: {department} | Target Exp: {min_years_experience} yrs
Required Skills: {key_skills}
{job_description}

=== CANDIDATE RESUME ===
Candidate Name: {candidate_name} | Total Exp: {total_experience_years} yrs
Skills: {technical_skills}, {tools_and_frameworks}
Work History: {work_experience}
Education: {education}

Return JSON with:
overall_score (1.0-10.0), fit_tier, skill_match_score, experience_match_score, 
justification, matched_skills, missing_skills, strengths, gaps, 
suggested_interview_questions, is_shortlisted.
```

---

## 🚀 Quick Start & Installation

### Option 1: Local Python Environment

#### 1. Clone & Enter Repository
```bash
git clone https://github.com/example/smart-resume-screener.git
cd smart-resume-screener
```

#### 2. Create and Activate Virtual Environment
```bash
# Windows
python -m venv venv
venv\Scripts\activate

# macOS / Linux
python3 -m venv venv
source venv/bin/activate
```

#### 3. Install Dependencies
```bash
pip install -r requirements.txt
```

#### 4. Configure Environment Variables (Optional)
Copy `.env.example` to `.env` and set your Gemini API key:
```bash
cp .env.example .env
```
*(If no API key is provided, the application runs in local NLP heuristic mode.)*

#### 5. Launch the Application
```bash
python run_app.py
```
Open your browser and navigate to:
- **Recruiter Dashboard**: [http://localhost:8000](http://localhost:8000)
- **Interactive Swagger API Docs**: [http://localhost:8000/docs](http://localhost:8000/docs)
- **Redoc Documentation**: [http://localhost:8000/redoc](http://localhost:8000/redoc)

---

### Option 2: Docker & Docker Compose

Run the entire application in an isolated container with a single command:

```bash
# Build and run with Docker Compose
docker-compose up --build
```

Or using standard Docker:
```bash
docker build -t smart-resume-screener .
docker run -p 8000:8000 -e GEMINI_API_KEY="your_api_key" smart-resume-screener
```

---

## 🧪 Running Automated Tests

Run the comprehensive pytest suite covering parsers, matchers, schemas, and REST endpoints:

```bash
pytest backend/tests -v
```

---

## 📡 REST API Reference

| Method | Endpoint | Description |
|---|---|---|
| `GET` | `/api/health` | System health check and database statistics |
| `POST` | `/api/seed-samples` | Seed 3 sample jobs and 5 candidate resumes |
| `GET` | `/api/jobs` | List all job descriptions with screening counts |
| `POST` | `/api/jobs` | Create a new job description |
| `GET` | `/api/jobs/{id}` | Get job description details |
| `DELETE` | `/api/jobs/{id}` | Delete job posting |
| `POST` | `/api/resumes/upload` | Upload & parse multi-format resume files (PDF, TXT) |
| `POST` | `/api/resumes/raw-text` | Ingest pasted text resume |
| `GET` | `/api/resumes` | List all parsed resumes with extracted skill tags |
| `DELETE` | `/api/resumes/{id}` | Delete candidate resume |
| `POST` | `/api/screen` | Execute AI screening for a job description |
| `GET` | `/api/screen/job/{id}` | Get ranked leaderboard with filtering options |
| `GET` | `/api/export/{id}/csv` | Export screening report to CSV |
| `GET` | `/api/export/{id}/json` | Export screening report to JSON |

---

## 🌐 Cloud Deployment Guide

### Deploy to Render
1. Push this repository to GitHub.
2. Log into [Render.com](https://render.com) and click **New +** -> **Blueprint**.
3. Connect your repository — Render will automatically read `render.yaml`.
4. Set `GEMINI_API_KEY` under Environment Variables.

### Deploy to Railway / Hugging Face Spaces / GCP Cloud Run
- **Railway**: Simply link GitHub repository. `Procfile` is pre-configured.
- **GCP Cloud Run**:
  ```bash
  gcloud run deploy smart-resume-screener --source . --port 8000 --allow-unauthenticated
  ```

---

## 📄 License
This project is licensed under the MIT License.
