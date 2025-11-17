"""
Sequential course materials processing - processes PDFs one at a time with delays

This script:
1. Auto-generates materials-mapping.json using LLM if it doesn't exist
2. Reads materials-mapping.json to know which PDFs belong to which topics
3. For each topic with materials, triggers ingestion with correct parent_topic
4. WAITS between each PDF to avoid asyncio event loop conflicts
5. Fully automated - no manual mapping required!
"""
import json
import sys
import requests
import time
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


def wait_for_processing_complete(processing_id: str, timeout=600):
    """
    Poll processing status until complete or timeout
    
    Args:
        processing_id: The processing ID returned from ingestion
        timeout: Maximum seconds to wait (default 10 minutes)
    
    Returns:
        True if completed successfully, False otherwise
    """
    api_url = f"http://localhost:8000/api/status/{processing_id}"
    start_time = time.time()
    
    while (time.time() - start_time) < timeout:
        try:
            response = requests.get(api_url, timeout=10)
            if response.status_code == 200:
                status_data = response.json()
                status = status_data.get('status')
                message = status_data.get('message', '')
                
                if status == 'completed':
                    print(f"      ✅ Completed: {message}")
                    return True
                elif status == 'failed':
                    print(f"      ❌ Failed: {message}")
                    return False
                else:
                    # Still processing - show progress
                    print(f"      ⏳ {status}: {message}")
                    time.sleep(5)  # Check every 5 seconds
            else:
                print(f"      ⚠️  Status check failed: {response.status_code}")
                time.sleep(5)
        except Exception as e:
            print(f"      ⚠️  Status check error: {str(e)}")
            time.sleep(5)
    
    print(f"      ⏰ Timeout after {timeout}s")
    return False


def process_course_materials(course_id: str, materials_dir: Path, mapping_file: Path, wait_between_pdfs=10):
    """
    Process all materials for a course based on materials-mapping.json
    Processes PDFs sequentially with delays to avoid async conflicts
    
    Args:
        course_id: Course identifier (e.g., "EEE_F111")
        materials_dir: Path to materials directory
        mapping_file: Path to materials-mapping.json
        wait_between_pdfs: Seconds to wait between PDF submissions (default 10)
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
    print(f"Mode: SEQUENTIAL (one PDF at a time with {wait_between_pdfs}s delays)")
    print(f"{'='*80}\n")
    
    total_topics = len(materials_mapping)
    processed_topics = 0
    processed_pdfs = 0
    failed_pdfs = 0
    
    api_url = "http://localhost:8000/api/ingest"
    
    for topic_name, pdf_files in materials_mapping.items():
        print(f"\n📚 Topic: {topic_name}")
        print(f"   PDFs to process: {len(pdf_files)}")
        
        for i, pdf_file in enumerate(pdf_files, 1):
            pdf_path = materials_dir / pdf_file
            
            if not pdf_path.exists():
                print(f"   ⚠️  [{i}/{len(pdf_files)}] PDF not found: {pdf_file}")
                failed_pdfs += 1
                continue
            
            print(f"\n   [{i}/{len(pdf_files)}] Processing: {pdf_file}")
            
            # Prepare API payload
            payload = {
                "paths": [str(pdf_path)],
                "course_label": course_id,
                "course_graph_type": "Materials",
                "parent_topic": topic_name  # Automatically set from mapping!
            }
            
            try:
                # Submit PDF for processing
                response = requests.post(api_url, json=payload, timeout=300)
                
                if response.status_code == 200:
                    result = response.json()
                    processing_id = result.get('processing_id')
                    print(f"      ✅ Started processing (ID: {processing_id})")
                    processed_pdfs += 1
                    
                    # Add fixed delay before next PDF (no status checking)
                    # Typical PDF takes 5-10 minutes: Docling (1-5 min) + KG extraction (2-5 min)
                    # We'll wait 8 minutes to be safe
                    wait_time = 480  # 8 minutes
                    if i < len(pdf_files):  # Don't wait after last PDF in topic
                        print(f"      ⏸️  Waiting {wait_time}s (8 min) for PDF to complete before next submission...")
                        time.sleep(wait_time)
                else:
                    print(f"      ❌ Failed to submit: {response.status_code} - {response.text}")
                    failed_pdfs += 1
                    
            except Exception as e:
                print(f"      ❌ Error: {str(e)}")
                failed_pdfs += 1
        
        processed_topics += 1
        print(f"\n   ✅ Topic complete: {processed_topics}/{total_topics} topics")
    
    print(f"\n{'='*80}")
    print(f"SUMMARY")
    print(f"{'='*80}")
    print(f"Topics processed: {processed_topics}/{total_topics}")
    print(f"PDFs successfully processed: {processed_pdfs}")
    print(f"PDFs failed: {failed_pdfs}")
    print(f"\nRun python scripts/utils/check_materials.py to verify nodes in Neo4j.\n")


if __name__ == "__main__":
    if len(sys.argv) not in [2, 3]:
        print("Usage: python process_all_materials_sequential.py <COURSE_ID> [WAIT_SECONDS]")
        print('Example: python process_all_materials_sequential.py EEE_F111 10')
        print('\nWAIT_SECONDS: Delay between PDFs (default: 10 seconds)')
        sys.exit(1)
    
    course_id = sys.argv[1]
    wait_seconds = int(sys.argv[2]) if len(sys.argv) == 3 else 10
    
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
    
    # Process all materials sequentially with delays
    process_course_materials(course_id, materials_dir, mapping_file, wait_seconds)
