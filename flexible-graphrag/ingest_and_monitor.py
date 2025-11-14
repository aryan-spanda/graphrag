import requests
import time

# Start ingestion
print("Starting ingestion of EEE materials...")
response = requests.post(
    "http://localhost:8000/api/ingest",
    json={
        "data_source": "filesystem",
        "paths": ["C:\\Users\\f2019\\Documents\\flexible-graphrag\\flexible-graphrag\\eee - Material\\material"]
    }
)

result = response.json()
print(f"\n{'='*60}")
print(f"Processing started!")
print(f"Processing ID: {result['processing_id']}")
print(f"Status: {result['status']}")
print(f"{'='*60}\n")

processing_id = result['processing_id']

# Monitor progress
print("Monitoring progress (press Ctrl+C to stop monitoring)...\n")

try:
    while True:
        status_response = requests.get(f"http://localhost:8000/api/processing-status/{processing_id}")
        status = status_response.json()
        
        print(f"\rStatus: {status['status']:12} | Progress: {status['progress']:3}% | {status['message'][:60]:<60}", end='', flush=True)
        
        if status['status'] in ['completed', 'failed']:
            print("\n")
            print(f"{'='*60}")
            print(f"Final Status: {status['status'].upper()}")
            print(f"Message: {status['message']}")
            print(f"Started: {status['started_at']}")
            print(f"Updated: {status['updated_at']}")
            print(f"{'='*60}")
            
            if status['status'] == 'completed':
                print("\n✅ SUCCESS! Your documents are now indexed and ready for search!")
                print("\nNext steps:")
                print("1. Search: POST http://localhost:8000/api/search")
                print("2. Ask questions: POST http://localhost:8000/api/search (with query_type='qa')")
                print("3. View graph: http://localhost:7474 (Neo4j Browser)")
            else:
                print(f"\n❌ FAILED: {status['message']}")
            break
        
        time.sleep(2)  # Check every 2 seconds
        
except KeyboardInterrupt:
    print(f"\n\nMonitoring stopped. Processing ID: {processing_id}")
    print(f"Check status anytime: curl http://localhost:8000/api/processing-status/{processing_id}")
