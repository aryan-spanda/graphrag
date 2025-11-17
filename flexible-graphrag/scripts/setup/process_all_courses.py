"""
Process ALL courses automatically

Discovers all course folders in C:/Users/f2019/Documents/flexible-graphrag/courses
and processes their materials using LLM-based mapping.

Usage: python scripts/setup/process_all_courses.py
"""
import sys
from pathlib import Path
import subprocess
from dotenv import load_dotenv

# Load environment variables
load_dotenv()


def discover_courses(courses_base_path: Path):
    """
    Discover all course folders
    
    Returns:
        List of (course_folder_name, materials_dir) tuples
    """
    courses = []
    
    if not courses_base_path.exists():
        print(f"❌ Courses directory not found: {courses_base_path}")
        return courses
    
    # Find all subdirectories with a 'materials' folder
    for course_dir in courses_base_path.iterdir():
        if course_dir.is_dir():
            materials_dir = course_dir / "materials"
            if materials_dir.exists():
                # Check if there are any PDF files
                pdf_files = list(materials_dir.glob("*.pdf"))
                if pdf_files:
                    courses.append((course_dir.name, materials_dir))
    
    return courses


def process_all_courses():
    """Process all discovered courses"""
    
    # Base paths
    base_path = Path(__file__).parent.parent.parent
    courses_base_path = Path("C:/Users/f2019/Documents/flexible-graphrag/courses")
    
    print(f"\n{'='*80}")
    print(f"DISCOVERING COURSES")
    print(f"{'='*80}\n")
    print(f"📁 Scanning: {courses_base_path}\n")
    
    # Discover courses
    courses = discover_courses(courses_base_path)
    
    if not courses:
        print("❌ No courses with materials found!")
        return
    
    print(f"✅ Found {len(courses)} courses with materials:\n")
    for i, (course_name, materials_dir) in enumerate(courses, 1):
        pdf_count = len(list(materials_dir.glob("*.pdf")))
        print(f"   {i}. {course_name} ({pdf_count} PDFs)")
    
    print(f"\n{'='*80}")
    print(f"PROCESSING COURSES")
    print(f"{'='*80}\n")
    
    # Process each course
    for i, (course_name, materials_dir) in enumerate(courses, 1):
        print(f"\n{'='*60}")
        print(f"[{i}/{len(courses)}] Processing: {course_name}")
        print(f"{'='*60}\n")
        
        # Convert course folder name to course ID
        # EEE-F111 -> EEE_F111
        course_id = course_name.replace('-', '_')
        
        # Run process_all_materials.py for this course
        script_path = base_path / "scripts" / "setup" / "process_all_materials.py"
        
        result = subprocess.run(
            [sys.executable, str(script_path), course_id],
            cwd=base_path
        )
        
        if result.returncode != 0:
            print(f"\n⚠️  Warning: Processing failed for {course_name}")
        else:
            print(f"\n✅ Completed: {course_name}")
    
    print(f"\n{'='*80}")
    print(f"ALL COURSES PROCESSED")
    print(f"{'='*80}")
    print(f"Total courses: {len(courses)}")
    print(f"\nNote: Materials are being processed asynchronously in the background.")
    print(f"Run scripts/utils/verify_neo4j.py to check progress.\n")


if __name__ == "__main__":
    process_all_courses()
