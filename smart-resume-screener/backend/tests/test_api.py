import pytest
from fastapi.testclient import TestClient
from backend.app.main import app
from backend.app.db.database import init_db

client = TestClient(app)


@pytest.fixture(autouse=True)
def setup_database():
    init_db()


def test_health_endpoint():
    response = client.get("/api/health")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "healthy"
    assert "database_stats" in data


def test_create_and_list_jobs():
    payload = {
        "title": "Senior Cloud Architect",
        "company": "Enterprise Cloud Inc",
        "department": "Infrastructure",
        "location": "Remote",
        "experience_level": "Senior",
        "min_years_experience": 6.0,
        "description": "Architect enterprise cloud landing zones and Kubernetes platforms.",
        "requirements": "6+ years cloud, AWS, Kubernetes, Terraform.",
        "key_skills": ["AWS", "Kubernetes", "Terraform", "Python"]
    }
    create_res = client.post("/api/jobs", json=payload)
    assert create_res.status_code == 200
    job_data = create_res.json()
    assert job_data["title"] == payload["title"]
    assert job_data["id"] is not None
    
    # List jobs
    list_res = client.get("/api/jobs")
    assert list_res.status_code == 200
    jobs = list_res.json()
    assert any(j["id"] == job_data["id"] for j in jobs)


def test_raw_text_resume_ingestion_and_screening():
    # 1. Create a Job
    job_res = client.post("/api/jobs", json={
        "title": "Backend Python Developer",
        "description": "Looking for Python and FastAPI developer.",
        "requirements": "Python, FastAPI, SQL",
        "min_years_experience": 3.0,
        "key_skills": ["Python", "FastAPI", "SQL"]
    })
    job_id = job_res.json()["id"]

    # 2. Ingest raw text resume
    resume_text = """John Doe
Email: john.doe@example.com
Full Stack Python Developer with 4 years experience in Python, FastAPI, and PostgreSQL."""
    
    ingest_res = client.post(
        "/api/resumes/raw-text",
        data={
            "candidate_name": "John Doe",
            "filename": "john_doe.txt",
            "raw_text": resume_text
        }
    )
    assert ingest_res.status_code == 200
    resume_data = ingest_res.json()
    assert resume_data["candidate_name"] == "John Doe"
    resume_id = resume_data["id"]

    # 3. Screen candidate against the job
    screen_res = client.post("/api/screen", json={"job_id": job_id, "resume_ids": [resume_id]})
    assert screen_res.status_code == 200
    screen_results = screen_res.json()
    assert len(screen_results) == 1
    res = screen_results[0]
    assert res["overall_score"] >= 1.0
    assert len(res["justification"]) > 0

    # 4. Fetch leaderboard
    lead_res = client.get(f"/api/screen/job/{job_id}")
    assert lead_res.status_code == 200
    leaderboard = lead_res.json()
    assert leaderboard["total_screened"] == 1
    assert leaderboard["results"][0]["resume_id"] == resume_id


def test_seed_samples_endpoint():
    res = client.post("/api/seed-samples")
    assert res.status_code == 200
    data = res.json()
    assert "jobs_count" in data
    assert data["jobs_count"] >= 3
