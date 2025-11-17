"""
Check processing status of all submitted PDFs
"""
import requests
import time

# Get the processing IDs from the latest run (after timeout increase to 600s)
processing_ids = [
    ("19d1a4e6", "EHV formulae sheet (1).pdf", "Introduction to Hybrid and Electric vehicles"),
    ("f4cd5328", "Electric hybrid problem.pdf", "Introduction to Hybrid and Electric vehicles"),
    ("711569d2", "BMS paper.pdf", "Battery energy storage system"),
    ("6cbed4e2", "Fuel cell paper.pdf", "Fuel cell vehicles"),
    ("61c23e67", "Fuel cell Problem.pdf", "Fuel cell vehicles"),
    ("72e5f7a7", "Fuel Cell review paper.pdf", "Fuel cell vehicles"),
    ("bd4a6401", "thomas_fcev_vs_battery_evs.pdf", "Fuel cell vehicles"),
    ("2f5f5cce", "Prius problem.pdf", "Hybrid vehicle topology"),
    ("4ac691bb", "Ultracapacitors.pdf", "Hybrid vehicle topology"),
]

print("\n" + "="*80)
print("PROCESSING STATUS CHECK")
print("="*80 + "\n")

completed = 0
processing = 0
failed = 0

for proc_id, filename, topic in processing_ids:
    try:
        response = requests.get(f"http://localhost:8000/api/processing-status/{proc_id}")
        if response.status_code == 200:
            data = response.json()
            status = data.get('status', 'unknown')
            
            if status == 'completed':
                print(f"✅ {filename}")
                print(f"   Topic: {topic}")
                print(f"   Status: {status}\n")
                completed += 1
            elif status == 'processing':
                print(f"⏳ {filename}")
                print(f"   Topic: {topic}")
                print(f"   Status: {status}\n")
                processing += 1
            elif status == 'failed':
                error = data.get('error', 'Unknown error')
                print(f"❌ {filename}")
                print(f"   Topic: {topic}")
                print(f"   Status: {status}")
                print(f"   Error: {error}\n")
                failed += 1
            else:
                print(f"⚠️  {filename}")
                print(f"   Topic: {topic}")
                print(f"   Status: {status}\n")
        else:
            print(f"❓ {filename}")
            print(f"   Topic: {topic}")
            print(f"   Could not retrieve status (HTTP {response.status_code})\n")
    except Exception as e:
        print(f"❌ {filename}")
        print(f"   Error checking status: {e}\n")

print("="*80)
print(f"SUMMARY")
print("="*80)
print(f"✅ Completed: {completed}")
print(f"⏳ Processing: {processing}")
print(f"❌ Failed: {failed}")
print(f"Total: {len(processing_ids)}")
print()
