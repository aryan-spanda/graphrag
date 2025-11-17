"""
might be useful

Complete Materials Ingestion for EEE_F111 Course
Ingests all PDF materials with full content into Neo4j knowledge graph
"""
import requests
import json
from pathlib import Path
import time

# Configuration
COURSE_ID = "EEE_F111"
API_URL = "http://localhost:8000/api/ingest"
MATERIALS_DIR = Path(r"C:\Users\f2019\Documents\flexible-graphrag\courses\EEE-F111\materials")

# Load materials mapping
MAPPING_FILE = Path(r"C:\Users\f2019\Documents\flexible-graphrag\courses\EEE-F111\materials-mapping.json")

def load_materials_mapping():
    """Load the materials-mapping.json file"""
    if not MAPPING_FILE.exists():
        print(f"❌ Mapping file not found: {MAPPING_FILE}")
        print("Run: python flexible-graphrag/scripts/setup/llm_materials_mapper.py EEE_F111")
        return None
    
    with open(MAPPING_FILE, 'r') as f:
        data = json.load(f)
    return data.get('materials_mapping', {})

def ingest_material(pdf_path: str, topic_name: str):
    """
    Ingest a single PDF material into Neo4j
    
    Args:
        pdf_path: Absolute path to PDF file
        topic_name: Overview topic this material belongs to
    """
    payload = {
        "paths": [pdf_path],
        "data_source": "filesystem",
        "course_label": COURSE_ID,
        "course_graph_type": "Materials",
        "parent_topic": topic_name
    }
    
    try:
        response = requests.post(API_URL, json=payload, timeout=300)
        
        if response.status_code == 200:
            result = response.json()
            processing_id = result.get('processing_id', 'unknown')
            print(f"   ✅ Started processing (ID: {processing_id})")
            return True
        else:
            print(f"   ❌ Failed: {response.status_code}")
            print(f"   Error: {response.text}")
            return False
            
    except Exception as e:
        print(f"   ❌ Error: {str(e)}")
        return False

def main():
    print("="*80)
    print(f"INGESTING ALL MATERIALS FOR {COURSE_ID}")
    print("="*80)
    print()
    
    # Load mapping
    materials_mapping = load_materials_mapping()
    if not materials_mapping:
        return
    
    print(f"📚 Found {len(materials_mapping)} topics with materials\n")
    
    total_pdfs = sum(len(pdfs) for pdfs in materials_mapping.values())
    processed_pdfs = 0
    successful_pdfs = 0
    
    # Process each topic and its materials
    for topic_idx, (topic_name, pdf_files) in enumerate(materials_mapping.items(), 1):
        print(f"\n{'='*80}")
        print(f"[{topic_idx}/{len(materials_mapping)}] Topic: {topic_name}")
        print(f"{'='*80}")
        print(f"📄 {len(pdf_files)} PDF(s) to process\n")
        
        for pdf_idx, pdf_file in enumerate(pdf_files, 1):
            pdf_path = MATERIALS_DIR / pdf_file
            
            if not pdf_path.exists():
                print(f"[{pdf_idx}/{len(pdf_files)}] ⚠️  Not found: {pdf_file}")
                processed_pdfs += 1
                continue
            
            print(f"[{pdf_idx}/{len(pdf_files)}] 🔄 Processing: {pdf_file}")
            
            # Ingest the material
            success = ingest_material(str(pdf_path), topic_name)
            
            processed_pdfs += 1
            if success:
                successful_pdfs += 1
            
            # Brief pause between requests (optional, can remove if too slow)
            # time.sleep(1)
    
    # Summary
    print(f"\n{'='*80}")
    print("INGESTION SUMMARY")
    print(f"{'='*80}")
    print(f"Total PDFs: {total_pdfs}")
    print(f"Successfully submitted: {successful_pdfs}")
    print(f"Failed: {processed_pdfs - successful_pdfs}")
    print()
    print("⏳ Materials are being processed asynchronously.")
    print("   Processing time: ~2-5 minutes per PDF")
    print()
    print("📊 Check progress:")
    print("   1. Open Neo4j Browser: http://localhost:7474")
    print("   2. Run: MATCH (n:EEE_F111:Materials) RETURN count(n)")
    print()
    print("💬 Test chatbot:")
    print("   1. Open: http://localhost:3000")
    print("   2. Click on EEE_F111 course")
    print("   3. Switch to 'Ask Questions' tab")
    print("   4. Ask questions about the materials!")
    print()

if __name__ == "__main__":
    main()
