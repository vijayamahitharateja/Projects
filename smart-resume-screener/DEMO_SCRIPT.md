# 2–3 Minute Demo Video Script 🎬
## Smart Resume Screener: AI-Powered Candidate Matching

This document provides a step-by-step presentation script and recording guide for creating a high-impact **2–3 minute demo video** of the Smart Resume Screener project.

---

## ⏱️ Video Breakdown & Timeline (Total: 2 min 45 sec)

| Timestamp | Section | Visual Focus | Voiceover / Talking Points |
|---|---|---|---|
| **0:00 - 0:25** | **1. Introduction & The Problem** | Title Slide / Dashboard Header | *"Welcome to the demo of Smart Resume Screener. Traditional ATS systems rely on brittle keyword matching, rejecting great talent over trivial phrasing differences. Our platform uses Google Gemini 3.7 Flash to deeply understand resume context, extract structured entities, and compute semantic fit scores from 1 to 10 with clear hiring justifications."* |
| **0:25 - 0:50** | **2. Resume Ingestion & AI Entity Extraction** | "Resume Ingestion" Tab | *"Let's head over to the Ingestion tab. We support multi-format uploads including PDFs and plain text. When a resume is uploaded, our engine parses the raw text and prompts Gemini to extract structured data—including technical skills, soft skills, work timeline, and education. We can see candidates like Alex Chen, Sarah Connor, and David Kim neatly organized."* |
| **0:50 - 1:20** | **3. Defining Job Descriptions & Requirements** | "Job Descriptions" Tab | *"Next, let's check our Job Descriptions. Here we have a 'Senior Backend Engineer' role requiring Python, FastAPI, PostgreSQL, Kubernetes, and AWS with 5+ years of experience. We can easily create new job requisitions with target skill tags and minimum experience criteria."* |
| **1:20 - 1:55** | **4. Semantic Screening & Ranked Leaderboard** | "Candidate Screening" Tab | *"Now let's switch to Candidate Screening and click 'Screen Candidates'. In seconds, the AI evaluates every candidate against the job requirements. Look at the leaderboard: Alex Chen ranks #1 with an 8.8/10 Strong Fit and is automatically shortlisted. David Kim scores 6.2 as a Moderate Fit, while Sarah Connor is identified as a Low Fit for this backend role because her expertise is in frontend React development."* |
| **1:55 - 2:30** | **5. Candidate Deep Dive, Gaps & AI Questions** | Deep Dive Modal | *"Clicking 'Deep Dive Analysis' on Alex Chen opens our comprehensive candidate evaluation card. We see separate scores for Skill Alignment (9.0) and Experience (8.5), alongside an executive justification. Crucially, the AI outlines his exact strengths, highlights missing skills, and even generates tailored interview questions to probe technical depth during the interview."* |
| **2:30 - 2:45** | **6. Export & Conclusion** | CSV/JSON Export & Architecture Diagram | *"Finally, recruiters can export full screening reports to CSV or JSON with a single click. The project is built with FastAPI, SQLite, and containerized with Docker for 1-click cloud deployment. Thank you for watching!"* |

---

## 🛠️ Step-by-Step Recording Instructions

### Pre-recording Setup:
1. Start the application:
   ```bash
   python run_app.py
   ```
2. Open your browser to `http://localhost:8000`.
3. If database is empty, click the **"⚡ Load Sample Data"** button in the header.

### Live Action Sequence:
1. **Scene 1**: Show the dashboard overview, highlighting the modern UI and the "Gemini 3.7 Flash" badge.
2. **Scene 2**: Switch to the **Resume Ingestion** tab. Expand one candidate card (e.g., Alex Chen) to showcase the extracted skills tags and summary.
3. **Scene 3**: Switch to the **Job Descriptions** tab. Highlight the Senior Backend Engineer role and the Full Stack Developer role.
4. **Scene 4**: Switch back to **Candidate Screening**. Click the **"Screen Candidates"** button and observe the live leaderboard updating. Filter by "Shortlisted (>= 8.0)" and "Moderate".
5. **Scene 5**: Click **"Deep Dive Analysis"** on Alex Chen. Scroll through the Skill/Experience bars, the Executive Justification, Strengths & Gaps, and the Tailored Interview Questions.
6. **Scene 6**: Click the **CSV** export icon to download the summary spreadsheet, then show the clean Swagger docs at `/docs`.
