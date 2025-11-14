"""
Course Knowledge Graph Generator - API Version
Uses the running API server to process documents
"""
import os
import json
import sys
import time
import requests
from pathlib import Path

API_URL = "http://localhost:8000"

class CourseGraphGenerator:
    def __init__(self, course_path):
        self.course_path = Path(course_path)
        self.config_file = self.course_path / 'course-config.json'
        
        # Load course config
        with open(self.config_file, 'r') as f:
            self.course_config = json.load(f)
        
        self.course_code = self.course_config['course_code']
        self.handouts_path = self.course_path / self.course_config['structure']['handouts_path']
        self.materials_path = self.course_path / self.course_config['structure']['materials_path']
    
    def update_env_and_restart_needed(self, paths, collection_name, graph_type):
        """Returns message about manual steps needed"""
        paths_str = json.dumps([str(p) for p in paths])
        course_label = self.course_code.replace('-', '_')  # Convert EEE-F111 to EEE_F111
        
        print(f"\n{'='*60}")
        print(f"⚠️  Manual Configuration Required")
        print(f"{'='*60}\n")
        print(f"Please update your .env file:")
        print(f"\n1. Set SOURCE_PATHS to:")
        print(f"   {paths_str}")
        print(f"\n2. Set WEAVIATE_COLLECTION to:")
        print(f"   {collection_name}")
        print(f"\n3. Set COURSE_LABEL to:")
        print(f"   {course_label}")
        print(f"\n4. Set COURSE_GRAPH_TYPE to:")
        print(f"   {graph_type}")
        print(f"\n5. Restart the server (Ctrl+C and run: python start_server.py)")
        print(f"\n6. Run this script again with the same command")
        print(f"\n{'='*60}\n")
        print(f"💡 These labels enable multi-course organization:")
        print(f"   - Course: {course_label}")
        print(f"   - Graph Type: {graph_type}")
        print(f"   - Node labels will be: :{course_label}:{graph_type}:TYPE")
        print(f"\n{'='*60}\n")
        
        response = input("Have you completed these steps? (y/n): ")
        return response.lower() == 'y'
    
    def monitor_processing(self, processing_id, title):
        """Monitor processing status"""
        print(f"\nProcessing ID: {processing_id}")
        print(f"Monitoring {title}...\n")
        
        while True:
            try:
                response = requests.get(
                    f"{API_URL}/api/processing-status/{processing_id}",
                    timeout=30
                )
                
                if response.status_code == 200:
                    status_data = response.json()
                    status = status_data.get('status') or 'unknown'
                    progress = status_data.get('progress', 0)
                    message = status_data.get('message', '')
                    
                    print(f"\rStatus: {status:12} | Progress: {progress:3}% | {message[:60]}", end='', flush=True)
                    
                    if status in ['completed', 'failed']:
                        print(f"\n\n{'='*60}")
                        print(f"{title}: {status.upper()}")
                        print(f"{'='*60}\n")
                        
                        if status == 'completed':
                            print(f"✅ {title} generated successfully!")
                            return True
                        else:
                            print(f"❌ Failed: {message}")
                            return False
                
                time.sleep(2)
                
            except KeyboardInterrupt:
                print(f"\n\nMonitoring stopped.")
                return False
            except Exception as e:
                print(f"\nError: {e}")
                time.sleep(5)
    
    def process_handouts(self):
        """Process handouts to create course overview graph"""
        print(f"\n{'='*70}")
        print(f"  Processing Course Overview")
        print(f"  Course: {self.course_config['course_name']} ({self.course_code})")
        print(f"{'='*70}\n")
        
        handout_files = list(self.handouts_path.glob('*'))
        if not handout_files:
            print(f"❌ No handout files found in {self.handouts_path}")
            return False
        
        print(f"Found {len(handout_files)} handout file(s):")
        for f in handout_files:
            print(f"  - {f.name}")
        
        # Check if env is configured
        if not self.update_env_and_restart_needed(handout_files, f"{self.course_code}_Overview", "Overview"):
            print("\n⚠️  Configuration incomplete. Exiting.")
            return False
        
        # Trigger ingestion via API
        try:
            response = requests.post(f"{API_URL}/api/ingest", json={})
            
            if response.status_code != 200:
                print(f"❌ Error starting ingestion: {response.status_code}")
                print(response.text)
                return False
            
            result = response.json()
            processing_id = result.get('processing_id')
            
            return self.monitor_processing(processing_id, "Course Overview Graph")
            
        except Exception as e:
            print(f"❌ Error: {e}")
            return False
    
    def process_materials(self):
        """Process materials to create detailed topic graphs"""
        print(f"\n{'='*70}")
        print(f"  Processing Detailed Materials")
        print(f"  Course: {self.course_config['course_name']} ({self.course_code})")
        print(f"{'='*70}\n")
        
        material_files = list(self.materials_path.glob('*.pdf'))
        if not material_files:
            print(f"❌ No material files found in {self.materials_path}")
            return False
        
        print(f"Found {len(material_files)} material file(s):")
        for f in material_files:
            print(f"  - {f.name}")
        
        # Check if env is configured
        if not self.update_env_and_restart_needed(material_files, f"{self.course_code}_Materials", "Materials"):
            print("\n⚠️  Configuration incomplete. Exiting.")
            return False
        
        # Trigger ingestion via API
        try:
            response = requests.post(f"{API_URL}/api/ingest", json={})
            
            if response.status_code != 200:
                print(f"❌ Error starting ingestion: {response.status_code}")
                print(response.text)
                return False
            
            result = response.json()
            processing_id = result.get('processing_id')
            
            return self.monitor_processing(processing_id, "Detailed Materials Graph")
            
        except Exception as e:
            print(f"❌ Error: {e}")
            return False

def main():
    if len(sys.argv) < 2:
        print("Usage: python process_course_api.py <command> [course_path]")
        print("\nCommands:")
        print("  overview    - Process handouts only (course overview)")
        print("  materials   - Process materials only (detailed topics)")
        print("\nExample:")
        print('  python process_course_api.py overview "courses/EEE-F111"')
        sys.exit(1)
    
    command = sys.argv[1]
    course_path = sys.argv[2] if len(sys.argv) > 2 else "courses/EEE-F111"
    
    generator = CourseGraphGenerator(course_path)
    
    if command == 'overview':
        success = generator.process_handouts()
    elif command == 'materials':
        success = generator.process_materials()
    else:
        print(f"❌ Unknown command: {command}")
        sys.exit(1)
    
    if success:
        print(f"\n{'='*70}")
        print(f"✅ SUCCESS!")
        print(f"{'='*70}\n")
        print("📊 View your graph:")
        print(f"  Neo4j Browser: http://localhost:7474")
        print(f"  React UI: http://localhost:5174")
    else:
        print("\n❌ Processing failed.")
        sys.exit(1)

if __name__ == "__main__":
    main()
