"""
Automated course materials processing

This script:
1. Auto-generates materials-mapping.json using LLM if it doesn't exist
2. Reads materials-mapping.json to know which PDFs belong to which topics
3. For each topic with materials, triggers ingestion with correct parent_topic
4. Fully automated - no manual mapping required!
"""
import json
import sys
import requests
from pathlib import Path
import subprocess
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()


def generate_mapping_if_missing(course_id: str, mapping_file: Path):
    """Generate materials-mapping.json using LLM if it doesn't exist"""
    if not mapping_file.exists():
        print("📝 materials-mapping.json not found. Generating using LLM...\n")
        
        # Run LLM mapper
        script_path = Path(__file__).parent / "llm_materials_mapper.py"
        result = subprocess.run(
            [sys.executable, str(script_path), course_id],
            capture_output=True,
            text=True
        )
        
        if result.returncode != 0:
            print(f"❌ LLM mapper failed: {result.stderr}")
            return False
        
        print(result.stdout)
        
        if not mapping_file.exists():
            print("❌ LLM mapper did not create mapping file")
            return False
        
        print("✅ Materials mapping generated successfully!\n")
    
    return True


def process_course_materials(course_id: str, materials_dir: Path, mapping_file: Path):
    """
    Process all materials for a course based on materials-mapping.json
    
    Args:
        course_id: Course identifier (e.g., "EEE_F111")
        materials_dir: Path to materials directory
        mapping_file: Path to materials-mapping.json
    """
    
    # Auto-generate mapping if missing
    if not generate_mapping_if_missing(course_id, mapping_file):
        return
    
    # Load materials mapping
    with open(mapping_file, 'r') as f:
        mapping_data = json.load(f)
    
    materials_mapping = mapping_data.get('materials_mapping', {})
    
    if not materials_mapping:
        print("❌ No materials mapping found!")
        return
    
    print(f"\n{'='*80}")
    print(f"PROCESSING MATERIALS FOR COURSE: {course_id}")
    print(f"{'='*80}\n")
    
    total_topics = len(materials_mapping)
    processed_topics = 0
    processed_pdfs = 0
    
    api_url = "http://localhost:8000/api/ingest"
    
    for topic_name, pdf_files in materials_mapping.items():
        print(f"\n📚 Topic: {topic_name}")
        print(f"   PDFs: {len(pdf_files)}")
        
        for pdf_file in pdf_files:
            pdf_path = materials_dir / pdf_file
            
            if not pdf_path.exists():
                print(f"   ⚠️  PDF not found: {pdf_file}")
                continue
            
            print(f"   🔄 Processing: {pdf_file}")
            
            # Prepare API payload
            payload = {
                "paths": [str(pdf_path)],
                "course_label": course_id,
                "course_graph_type": "Materials",
                "parent_topic": topic_name  # Automatically set from mapping!
            }
            
            try:
                response = requests.post(api_url, json=payload, timeout=300)
                
                if response.status_code == 200:
                    result = response.json()
                    print(f"   ✅ Started processing (ID: {result.get('processing_id')})")
                    processed_pdfs += 1
                else:
                    print(f"   ❌ Failed: {response.status_code} - {response.text}")
                    
            except Exception as e:
                print(f"   ❌ Error: {str(e)}")
        
        processed_topics += 1
        print(f"   Progress: {processed_topics}/{total_topics} topics")
    
    print(f"\n{'='*80}")
    print(f"SUMMARY")
    print(f"{'='*80}")
    print(f"Topics processed: {processed_topics}/{total_topics}")
    print(f"PDFs submitted: {processed_pdfs}")
    print(f"\nNote: Processing happens asynchronously. PDFs will take 2-5 minutes each.")
    print(f"Run scripts/utils/verify_neo4j.py to check progress.\n")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        print("Usage: python process_all_materials.py <COURSE_ID>")
        print('Example: python process_all_materials.py EEE_F111')
        sys.exit(1)
    
    course_id = sys.argv[1]
    
    # Paths - use actual courses directory
    courses_base = Path("C:/Users/f2019/Documents/flexible-graphrag/courses")
    # Convert course_id to folder name (EEE_F111 -> EEE-F111)
    course_folder = course_id.replace('_', '-')
    courses_path = courses_base / course_folder
    materials_dir = courses_path / "materials"
    mapping_file = courses_path / "materials-mapping.json"
    
    # Validate paths
    if not courses_path.exists():
        print(f"❌ Course directory not found: {courses_path}")
        sys.exit(1)
    
    if not materials_dir.exists():
        print(f"❌ Materials directory not found: {materials_dir}")
        sys.exit(1)
    
    # Process all materials (will auto-generate mapping if missing)
    process_course_materials(course_id, materials_dir, mapping_file)
