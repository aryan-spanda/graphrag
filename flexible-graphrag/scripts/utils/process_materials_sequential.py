"""
Process all materials PDFs one at a time with proper parent_topic
Waits 8 minutes between each PDF to allow completion
"""
import requests
import time
import json

# Materials mapping
materials = {
    "Introduction to Hybrid and Electric vehicles": [
        "EHV formulae sheet (1).pdf",
        "Electric hybrid problem.pdf"
    ],
    "Battery energy storage system": [
        "BMS paper.pdf"
    ],
    "Fuel cell vehicles": [
        "Fuel cell paper.pdf",
        "Fuel cell Problem.pdf",
        "Fuel Cell review paper.pdf",
        "thomas_fcev_vs_battery_evs.pdf"
    ],
    "Hybrid vehicle topology": [
        "Prius problem.pdf",
        "Ultracapacitors.pdf"
    ]
}

base_path = "C:\\Users\\f2019\\Documents\\flexible-graphrag\\courses\\EEE-F111\\materials\\"
api_url = "http://localhost:8000/api/ingest"
wait_time = 480  # 8 minutes

print("\n" + "="*80)
print("SEQUENTIAL MATERIALS PROCESSING")
print("="*80)

total_pdfs = sum(len(pdfs) for pdfs in materials.values())
processed = 0

for topic, pdfs in materials.items():
    print(f"\n📚 Topic: {topic}")
    print(f"   PDFs: {len(pdfs)}\n")
    
    for pdf in pdfs:
        processed += 1
        pdf_path = base_path + pdf
        
        print(f"   [{processed}/{total_pdfs}] Processing: {pdf}")
        
        payload = {
            "paths": [pdf_path],
            "course_label": "EEE_F111",
            "course_graph_type": "Materials",
            "parent_topic": topic
        }
        
        try:
            response = requests.post(api_url, json=payload, timeout=30)
            if response.status_code == 200:
                result = response.json()
                print(f"      ✅ Started (ID: {result.get('processing_id')})")
                
                # Wait for completion
                if processed < total_pdfs:
                    print(f"      ⏸️  Waiting {wait_time}s (8 min) for completion...")
                    time.sleep(wait_time)
            else:
                print(f"      ❌ Failed: {response.status_code}")
        except Exception as e:
            print(f"      ❌ Error: {e}")

print(f"\n{'='*80}")
print(f"COMPLETE: Processed {processed}/{total_pdfs} PDFs")
print(f"Run: python scripts/utils/check_materials.py")
print(f"{'='*80}\n")
