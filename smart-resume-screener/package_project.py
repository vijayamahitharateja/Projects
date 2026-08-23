"""
Helper script to package the Smart Resume Screener project into a .zip file on your Desktop / Downloads.
Run with: python package_project.py
"""
import os
import shutil
import zipfile
from pathlib import Path

def create_zip():
    project_dir = Path(__file__).resolve().parent
    home_dir = Path.home()
    
    # Destination options
    desktop_dir = home_dir / "Desktop"
    downloads_dir = home_dir / "Downloads"
    
    dest_dir = desktop_dir if desktop_dir.exists() else (downloads_dir if downloads_dir.exists() else project_dir)
    zip_path = dest_dir / "smart-resume-screener.zip"
    
    print(f"📦 Packaging project from: {project_dir}")
    print(f"🎯 Target zip location:   {zip_path}")
    
    ignore_patterns = {
        "__pycache__", ".pytest_cache", ".git", "venv", "env",
        ".DS_Store", "Thumbs.db", "*.pyc"
    }
    
    with zipfile.ZipFile(zip_path, 'w', zipfile.ZIP_DEFLATED) as zipf:
        for root, dirs, files in os.walk(project_dir):
            # Exclude unwanted directories
            dirs[:] = [d for d in dirs if d not in ignore_patterns and not d.endswith(".egg-info")]
            
            for file in files:
                if file.endswith(".pyc") or file == "smart-resume-screener.zip":
                    continue
                file_path = Path(root) / file
                arcname = file_path.relative_to(project_dir)
                zipf.write(file_path, arcname)
                
    print(f"✅ Successfully created ZIP archive: {zip_path}")
    print(f"File Size: {zip_path.stat().st_size / 1024:.1f} KB")

if __name__ == "__main__":
    create_zip()
