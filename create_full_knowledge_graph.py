"""
Could be important

Complete Knowledge Graph Creation for EEE_F111
Uses the proper /api/ingest endpoint to create comprehensive knowledge graphs
Processing time: ~1 hour for all 9 PDFs

This script:
1. Processes each PDF material through the full pipeline
2. Extracts entities, relationships, and embeddings
3. Creates proper knowledge graph in Neo4j
4. Stores vectors in Weaviate for semantic search
"""
import requests
import json
from pathlib import Path
import time
from datetime import datetime

# Configuration
COURSE_ID = "EEE_F111"
API_URL = "http://localhost:8000/api/ingest"
MATERIALS_DIR = Path(r"C:\Users\f2019\Documents\flexible-graphrag\courses\EEE-F111\materials")
MAPPING_FILE = Path(r"C:\Users\f2019\Documents\flexible-graphrag\courses\EEE-F111\materials-mapping.json")

def load_materials_mapping():
    """Load materials-mapping.json"""
    if not MAPPING_FILE.exists():
        print(f"❌ Mapping file not found: {MAPPING_FILE}")
        print("Run: python flexible-graphrag/scripts/setup/llm_materials_mapper.py EEE_F111")
        return None
    
    with open(MAPPING_FILE, 'r') as f:
        data = json.load(f)
    return data.get('materials_mapping', {})

def process_material(pdf_path: str, topic_name: str, pdf_name: str):
    """
    Process a single PDF through the complete knowledge graph pipeline
    
    Args:
        pdf_path: Absolute path to PDF
        topic_name: Parent overview topic
        pdf_name: Name of the PDF file
        
    Returns:
        dict: Processing result with ID
    """
    payload = {
        "paths": [pdf_path],
        "data_source": "filesystem",
        "course_label": COURSE_ID,
        "course_graph_type": "Materials",
        "parent_topic": topic_name
    }
    
    try:
        print(f"   📤 Sending to API: {pdf_name}")
        response = requests.post(API_URL, json=payload, timeout=600)
        
        if response.status_code == 200:
            result = response.json()
            processing_id = result.get('processing_id', 'unknown')
            print(f"   ✅ Processing started (ID: {processing_id})")
            return {
                "success": True,
                "processing_id": processing_id,
                "pdf": pdf_name,
                "topic": topic_name
            }
        else:
            print(f"   ❌ API Error {response.status_code}: {response.text[:200]}")
            return {"success": False, "error": response.text, "pdf": pdf_name}
            
    except requests.exceptions.Timeout:
        print(f"   ⏱️  Request timeout (this is normal for large PDFs)")
        return {"success": True, "processing_id": "async", "pdf": pdf_name}
    except Exception as e:
        print(f"   ❌ Error: {str(e)}")
        return {"success": False, "error": str(e), "pdf": pdf_name}

def main():
    start_time = datetime.now()
    
    print("="*80)
    print(f"COMPREHENSIVE KNOWLEDGE GRAPH CREATION FOR {COURSE_ID}")
    print("="*80)
    print(f"Started at: {start_time.strftime('%Y-%m-%d %H:%M:%S')}")
    print()
    print("⚠️  This process takes approximately 1 hour for 9 PDFs")
    print("   Each PDF: ~5-10 minutes (entity extraction + embeddings + graph)")
    print()
    
    # Load mapping
    materials_mapping = load_materials_mapping()
    if not materials_mapping:
        return
    
    print(f"📚 Found {len(materials_mapping)} topics with materials")
    total_pdfs = sum(len(pdfs) for pdfs in materials_mapping.values())
    print(f"📄 Total PDFs to process: {total_pdfs}")
    print()
    
    confirm = input("Continue with full knowledge graph creation? (yes/no): ")
    if confirm.lower() not in ['yes', 'y']:
        print("Cancelled.")
        return
    
    print()
    print("="*80)
    print("STARTING PROCESSING")
    print("="*80)
    print()
    
    processed_pdfs = 0
    successful_pdfs = 0
    results = []
    
    # Process each topic and its materials
    for topic_idx, (topic_name, pdf_files) in enumerate(materials_mapping.items(), 1):
        print(f"\n{'='*80}")
        print(f"[{topic_idx}/{len(materials_mapping)}] Topic: {topic_name}")
        print(f"{'='*80}")
        print(f"📄 {len(pdf_files)} PDF(s)")
        print()
        
        for pdf_idx, pdf_file in enumerate(pdf_files, 1):
            pdf_path = MATERIALS_DIR / pdf_file
            
            if not pdf_path.exists():
                print(f"[{pdf_idx}/{len(pdf_files)}] ⚠️  Not found: {pdf_file}")
                processed_pdfs += 1
                continue
            
            print(f"[{pdf_idx}/{len(pdf_files)}] 🔄 Processing: {pdf_file}")
            print(f"   📍 Topic: {topic_name}")
            print(f"   📂 Path: {pdf_path}")
            
            # Process the material
            result = process_material(str(pdf_path), topic_name, pdf_file)
            results.append(result)
            
            processed_pdfs += 1
            if result['success']:
                successful_pdfs += 1
            
            # Show progress
            progress = (processed_pdfs / total_pdfs) * 100
            print(f"   📊 Progress: {processed_pdfs}/{total_pdfs} ({progress:.1f}%)")
            
            # Small delay between PDFs
            if pdf_idx < len(pdf_files):
                print(f"   ⏳ Waiting 2 seconds before next PDF...")
                time.sleep(2)
            print()
    
    # Summary
    end_time = datetime.now()
    duration = end_time - start_time
    
    print()
    print("="*80)
    print("PROCESSING SUMMARY")
    print("="*80)
    print(f"Started:  {start_time.strftime('%Y-%m-%d %H:%M:%S')}")
    print(f"Finished: {end_time.strftime('%Y-%m-%d %H:%M:%S')}")
    print(f"Duration: {duration}")
    print()
    print(f"Total PDFs:           {total_pdfs}")
    print(f"Successfully started: {successful_pdfs}")
    print(f"Failed:               {processed_pdfs - successful_pdfs}")
    print()
    
    # Show results by topic
    print("📊 Results by Topic:")
    print("-" * 80)
    for topic_name in materials_mapping.keys():
        topic_results = [r for r in results if r.get('topic') == topic_name and r.get('success')]
        print(f"  {topic_name:50} → {len(topic_results)} PDFs processed")
    print()
    
    # Processing IDs
    print("🆔 Processing IDs:")
    print("-" * 80)
    for result in results:
        if result.get('success'):
            proc_id = result.get('processing_id', 'N/A')
            pdf = result.get('pdf', 'N/A')
            print(f"  {pdf:50} → {proc_id}")
    print()
    
    print("="*80)
    print("NEXT STEPS")
    print("="*80)
    print()
    print("⏳ PDFs are being processed asynchronously in the background")
    print("   This will take approximately 1 hour total")
    print()
    print("📊 Monitor progress:")
    print("   1. Check flexible-graphrag backend logs")
    print("   2. Run: python verify_knowledge_graph.py")
    print("   3. Open Neo4j Browser: http://localhost:7474")
    print("      Query: MATCH (n:EEE_F111:Materials) RETURN count(n)")
    print()
    print("💬 After processing completes, test the chatbot:")
    print("   1. Open: http://localhost:3000")
    print("   2. Click EEE_F111 → 'Ask Questions' tab")
    print("   3. Ask questions about the course materials")
    print()
    print("Expected final node count: 10,000-50,000 nodes (entities + relationships)")
    print()

if __name__ == "__main__":
    main()
