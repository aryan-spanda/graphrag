"""
Process course documents with automatic configuration
No need to edit .env file - pass everything as parameters
"""
import requests
import sys
import time
from pathlib import Path
import json

API_URL = "http://localhost:8000"

def process_course_documents(source_paths, collection_name, course_label, graph_type):
    """
    Process documents by sending configuration directly to API
    
    Args:
        source_paths: List of file/folder paths to process
        collection_name: Weaviate collection name (e.g., "EEE_F111_Overview")
        course_label: Course label for Neo4j (e.g., "EEE_F111")
        graph_type: Type of graph ("Overview" or "Materials")
    """
    print(f"\n{'='*70}")
    print(f"  Processing: {graph_type}")
    print(f"  Course: {course_label}")
    print(f"  Collection: {collection_name}")
    print(f"{'='*70}\n")
    
    # Send request with all configuration
    payload = {
        "source_paths": source_paths,
        "weaviate_collection": collection_name,
        "course_label": course_label,
        "course_graph_type": graph_type
    }
    
    try:
        response = requests.post(
            f"{API_URL}/api/ingest-with-config",
            json=payload,
            timeout=30
        )
        
        if response.status_code != 200:
            print(f"❌ Error: {response.status_code}")
            print(response.text)
            return False
        
        result = response.json()
        processing_id = result.get('processing_id')
        
        # Monitor progress
        return monitor_processing(processing_id, graph_type)
        
    except requests.exceptions.ConnectionError:
        print(f"❌ Cannot connect to server at {API_URL}")
        print("   Make sure the server is running: python start_server.py")
        return False
    except Exception as e:
        print(f"❌ Error: {e}")
        return False

def monitor_processing(processing_id, title):
    """Monitor processing status"""
    print(f"\nProcessing ID: {processing_id}")
    print(f"Monitoring {title}...\n")
    
    start_time = time.time()
    
    while True:
        try:
            response = requests.get(
                f"{API_URL}/api/processing-status/{processing_id}",
                timeout=30
            )
            
            if response.status_code == 200:
                status_data = response.json()
                status = status_data.get('status', 'unknown')
                progress = status_data.get('progress', 0)
                message = status_data.get('message', '')
                elapsed = int(time.time() - start_time)
                
                print(f"\rStatus: {status:12} | Progress: {progress:3}% | Elapsed: {elapsed}s | {message[:40]:40}", end='', flush=True)
                
                if status == 'completed':
                    print(f"\n\n{'='*70}")
                    print(f"✅ {title} COMPLETED!")
                    print(f"{'='*70}\n")
                    return True
                
                if status == 'failed':
                    print(f"\n\n{'='*70}")
                    print(f"❌ PROCESSING FAILED")
                    print(f"{'='*70}")
                    print(f"Error: {message}\n")
                    return False
            
            time.sleep(2)
            
        except KeyboardInterrupt:
            print(f"\n\nMonitoring stopped.")
            return False
        except Exception as e:
            print(f"\nError: {e}")
            time.sleep(5)

def main():
    if len(sys.argv) < 2:
        print("Usage: python process_course_simple.py <command> [course_code]")
        print("\nCommands:")
        print("  overview    - Process handouts (course overview)")
        print("  materials   - Process materials (detailed topics)")
        print("  both        - Process both (overview then materials)")
        print("\nExamples:")
        print('  python process_course_simple.py overview EEE-F111')
        print('  python process_course_simple.py materials EEE-F111')
        print('  python process_course_simple.py both EEE-F111')
        sys.exit(1)
    
    command = sys.argv[1]
    course_code = sys.argv[2] if len(sys.argv) > 2 else "EEE-F111"
    
    # Convert course code to label (EEE-F111 -> EEE_F111)
    course_label = course_code.replace('-', '_')
    
    # Build paths
    base_path = Path(f"C:/Users/f2019/Documents/flexible-graphrag/courses/{course_code}")
    handouts_path = base_path / "handouts"
    materials_path = base_path / "materials"
    
    if command == 'overview':
        handout_files = [str(f) for f in handouts_path.glob('*') if f.is_file()]
        if not handout_files:
            print(f"❌ No handout files found in {handouts_path}")
            sys.exit(1)
        
        success = process_course_documents(
            source_paths=handout_files,
            collection_name=f"{course_label}_Overview",
            course_label=course_label,
            graph_type="Overview"
        )
        
    elif command == 'materials':
        material_files = [str(f) for f in materials_path.glob('*.pdf')]
        if not material_files:
            print(f"❌ No PDF files found in {materials_path}")
            sys.exit(1)
        
        print(f"Found {len(material_files)} PDF files")
        
        success = process_course_documents(
            source_paths=material_files,
            collection_name=f"{course_label}_Materials",
            course_label=course_label,
            graph_type="Materials"
        )
        
    elif command == 'both':
        print("Processing overview first...")
        handout_files = [str(f) for f in handouts_path.glob('*') if f.is_file()]
        success1 = process_course_documents(
            source_paths=handout_files,
            collection_name=f"{course_label}_Overview",
            course_label=course_label,
            graph_type="Overview"
        )
        
        if success1:
            print("\nProcessing materials...")
            material_files = [str(f) for f in materials_path.glob('*.pdf')]
            success = process_course_documents(
                source_paths=material_files,
                collection_name=f"{course_label}_Materials",
                course_label=course_label,
                graph_type="Materials"
            )
        else:
            success = False
    else:
        print(f"❌ Unknown command: {command}")
        sys.exit(1)
    
    if success:
        print(f"\n{'='*70}")
        print("✅ SUCCESS!")
        print(f"{'='*70}\n")
        print("View your graph:")
        print(f"  Neo4j Browser: http://localhost:7474")
        print(f"  Query: MATCH (n:{course_label}) RETURN n LIMIT 50")
    else:
        sys.exit(1)

if __name__ == "__main__":
    main()
