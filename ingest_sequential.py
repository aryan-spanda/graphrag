"""
Sequential Materials Ingestion - One PDF at a Time
Processes materials sequentially to avoid async event loop conflicts
"""
import requests
import json
from pathlib import Path
import time

# Configuration
COURSE_ID = "EEE_F111"
API_URL = "http://localhost:8000/api/ingest"
MATERIALS_DIR = Path(r"C:\Users\f2019\Documents\flexible-graphrag\courses\EEE-F111\materials")
DELAY_BETWEEN_PDFS = 120  # 2 minutes between each PDF

# Load materials mapping
MAPPING_FILE = Path(r"C:\Users\f2019\Documents\flexible-graphrag\courses\EEE-F111\materials-mapping.json")

def load_materials_mapping():
    """Load the materials-mapping.json file"""
    if not MAPPING_FILE.exists():
        print(f"❌ Mapping file not found: {MAPPING_FILE}")
        return None
    
    with open(MAPPING_FILE, 'r') as f:
        data = json.load(f)
    return data.get('materials_mapping', {})

def ingest_material(pdf_path: str, topic_name: str, pdf_num: int, total_pdfs: int):
    """Ingest a single PDF material"""
    payload = {
        "paths": [pdf_path],
        "data_source": "filesystem",
        "course_label": COURSE_ID,
        "course_graph_type": "Materials",
        "parent_topic": topic_name
    }
    
    print(f"\n{'='*80}")
    print(f"[{pdf_num}/{total_pdfs}] Processing: {Path(pdf_path).name}")
    print(f"Topic: {topic_name}")
    print(f"{'='*80}")
    
    try:
        print("📤 Sending request...")
        response = requests.post(API_URL, json=payload, timeout=300)
        
        if response.status_code == 200:
            result = response.json()
            file_id = result.get('file_ids', ['unknown'])[0]
            print(f"✅ Started processing (ID: {file_id})")
            return True
        else:
            print(f"❌ Failed: {response.status_code}")
            print(f"   {response.text}")
            return False
            
    except Exception as e:
        print(f"❌ Error: {str(e)}")
        return False

def main():
    print("="*80)
    print("SEQUENTIAL MATERIALS INGESTION - ONE PDF AT A TIME")
    print("="*80)
    print(f"⏱️  Delay between PDFs: {DELAY_BETWEEN_PDFS} seconds")
    print()
    
    # Load mapping
    mapping = load_materials_mapping()
    if not mapping:
        return
    
    # Count total PDFs
    total_pdfs = sum(len(pdfs) for pdfs in mapping.values())
    print(f"📚 Total PDFs to process: {total_pdfs}")
    
    # Process sequentially
    processed = 0
    failed = 0
    pdf_num = 0
    
    for topic_name, pdf_files in mapping.items():
        print(f"\n{'='*80}")
        print(f"Topic: {topic_name}")
        print(f"PDFs: {len(pdf_files)}")
        print(f"{'='*80}")
        
        for pdf_file in pdf_files:
            pdf_num += 1
            pdf_path = str(MATERIALS_DIR / pdf_file)
            
            if not Path(pdf_path).exists():
                print(f"❌ File not found: {pdf_file}")
                failed += 1
                continue
            
            # Ingest this PDF
            success = ingest_material(pdf_path, topic_name, pdf_num, total_pdfs)
            
            if success:
                processed += 1
                
                # Wait before next PDF (except for last one)
                if pdf_num < total_pdfs:
                    print(f"\n⏳ Waiting {DELAY_BETWEEN_PDFS} seconds before next PDF...")
                    for i in range(DELAY_BETWEEN_PDFS, 0, -10):
                        print(f"   {i} seconds remaining...", end='\r')
                        time.sleep(10)
                    print()
            else:
                failed += 1
    
    # Summary
    print(f"\n{'='*80}")
    print("INGESTION SUMMARY")
    print(f"{'='*80}")
    print(f"Total PDFs: {total_pdfs}")
    print(f"Successfully processed: {processed}")
    print(f"Failed: {failed}")
    print()
    
    if processed > 0:
        print("📊 Check progress:")
        print("   python verify_knowledge_graph.py")
        print()
        print("💬 Test chatbot:")
        print("   http://localhost:3000")

if __name__ == "__main__":
    main()
