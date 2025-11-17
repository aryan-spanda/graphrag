"""
Test script to verify async event loop fix by processing a single PDF
"""
import requests
import time
import sys

BASE_URL = "http://localhost:8000"
PDF_FILE = "Electric hybrid problem.pdf"
PARENT_TOPIC = "Introduction to Hybrid and Electric vehicles"

print(f"Testing async fix with: {PDF_FILE}")
print(f"Parent topic: {PARENT_TOPIC}")
print("-" * 80)

# Check if backend is running
try:
    health = requests.get(f"{BASE_URL}/health", timeout=5)
    print(f"✅ Backend is running (status: {health.status_code})")
except requests.exceptions.RequestException as e:
    print(f"❌ Backend not running: {e}")
    print("Please start the backend first with: cd flexible-graphrag; python start.py")
    sys.exit(1)

# Submit processing request
print(f"\nSubmitting {PDF_FILE} for processing...")
payload = {
    "source_type": "materials",
    "course_label": "EEE_F111",
    "source_path": f"C:/Users/f2019/Documents/flexible-graphrag/sample-docs/EEE - Material/{PDF_FILE}",
    "parent_topic": PARENT_TOPIC,
    "force_reprocess": True
}

try:
    response = requests.post(
        f"{BASE_URL}/api/ingest",
        json=payload,
        timeout=10
    )
    
    if response.status_code == 200:
        result = response.json()
        task_id = result.get("task_id")
        print(f"✅ Processing started (Task ID: {task_id})")
        print("\nMonitoring backend logs for errors...")
        print("Watch for:")
        print("  - 'PropertyGraphIndex creation completed' = SUCCESS")
        print("  - 'Task attached to a different loop' = ASYNC ERROR STILL EXISTS")
        print("  - 'Runtime error' = OTHER ERROR")
        print("\nCheck backend console for real-time progress...")
    else:
        print(f"❌ Failed to start processing: {response.status_code}")
        print(f"Response: {response.text}")
        
except requests.exceptions.RequestException as e:
    print(f"❌ Request failed: {e}")
