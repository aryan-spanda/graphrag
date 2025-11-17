"""
Ingest materials for a SINGLE topic

This creates a Materials graph for one specific topic, with parent_topic set correctly.

Usage:
    python scripts/setup/ingest_topic_materials.py EEE_F111 "Battery energy storage system"
"""
import sys
import requests
import json
from pathlib import Path
import time

def ingest_topic_materials(course_id: str, parent_topic: str):
    """
    Ingest materials for a specific topic
    
    Args:
        course_id: Course code (e.g., "EEE_F111")
        parent_topic: Topic name (e.g., "Battery energy storage system")
    """
    
    # Paths
    course_dir = Path(f"C:/Users/f2019/Documents/flexible-graphrag/courses/{course_id}")
    materials_dir = course_dir / "materials"
    mapping_file = course_dir / "materials-mapping.json"
    
    # Validate
    if not materials_dir.exists():
        print(f"❌ Materials directory not found: {materials_dir}")
        return False
    
    if not mapping_file.exists():
        print(f"❌ Mapping file not found: {mapping_file}")
        print("   Run llm_materials_mapper.py first!")
        return False
    
    # Load mapping
    with open(mapping_file, 'r') as f:
        mapping = json.load(f)
    
    # Find PDFs for this topic
    topic_pdfs = []
    for topic, pdfs in mapping.items():
        if topic.lower() == parent_topic.lower():
            topic_pdfs = pdfs
            break
    
    if not topic_pdfs:
        print(f"❌ No PDFs found for topic: {parent_topic}")
        return False
    
    print(f"\n📚 Ingesting materials for topic: {parent_topic}")
    print(f"   Course: {course_id}")
    print(f"   PDFs: {len(topic_pdfs)}")
    print(f"   Files: {', '.join(topic_pdfs)}\n")
    
    # Prepare ingestion request
    api_url = "http://localhost:8000/api/ingest"
    
    payload = {
        "data_source": "filesystem",
        "paths": [str(materials_dir)],
        "course_label": course_id,
        "course_graph_type": "Materials",
        "parent_topic": parent_topic  # This is the KEY parameter!
    }
    
    print(f"🚀 Starting ingestion...")
    print(f"   API: {api_url}")
    print(f"   Payload: {json.dumps(payload, indent=2)}\n")
    
    try:
        response = requests.post(api_url, json=payload)
        response.raise_for_status()
        
        result = response.json()
        processing_id = result.get("processing_id")
        
        print(f"✅ Ingestion started!")
        print(f"   Processing ID: {processing_id}")
        print(f"   Status: {result.get('status')}")
        print(f"   Message: {result.get('message')}\n")
        
        # Monitor progress
        status_url = f"http://localhost:8000/api/processing-status/{processing_id}"
        
        while True:
            time.sleep(10)  # Check every 10 seconds
            
            status_response = requests.get(status_url)
            status_data = status_response.json()
            
            status = status_data.get("status")
            message = status_data.get("message")
            progress = status_data.get("progress", 0)
            
            print(f"⏳ Status: {status} ({progress}%) - {message}")
            
            if status == "completed":
                print(f"\n✅ COMPLETED!")
                print(f"   Topic: {parent_topic}")
                print(f"   Materials graph created successfully!\n")
                return True
            
            elif status == "failed":
                print(f"\n❌ FAILED!")
                print(f"   Error: {message}\n")
                return False
        
    except requests.exceptions.RequestException as e:
        print(f"❌ API Error: {e}")
        return False


if __name__ == "__main__":
    if len(sys.argv) < 3:
        print("Usage: python scripts/setup/ingest_topic_materials.py <course_id> <parent_topic>")
        print('Example: python scripts/setup/ingest_topic_materials.py EEE_F111 "Battery energy storage system"')
        sys.exit(1)
    
    course_id = sys.argv[1]
    parent_topic = sys.argv[2]
    
    success = ingest_topic_materials(course_id, parent_topic)
    sys.exit(0 if success else 1)
