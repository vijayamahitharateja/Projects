"""
Smart Resume Screener - Application Entrypoint
Run with: python run_app.py
"""
import sys
import uvicorn
from pathlib import Path

# Ensure project root is in sys.path
root_dir = Path(__file__).resolve().parent
if str(root_dir) not in sys.path:
    sys.path.insert(0, str(root_dir))

if __name__ == "__main__":
    print("=" * 65)
    print("🚀 Starting Smart Resume Screener (Gemini 3.7 Flash AI Engine)")
    print("📍 Recruiter Dashboard: http://localhost:8000")
    print("📖 Swagger API Docs:    http://localhost:8000/docs")
    print("📖 Redoc API Docs:      http://localhost:8000/redoc")
    print("=" * 65)
    uvicorn.run("backend.app.main:app", host="0.0.0.0", port=8000, reload=True)
