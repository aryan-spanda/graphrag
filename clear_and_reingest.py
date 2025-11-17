"""
Clear Materials nodes and re-ingest with improved entity extraction
"""
from neo4j import GraphDatabase
import requests
import time

NEO4J_URI = "bolt://localhost:7687"
NEO4J_USER = "neo4j"
NEO4J_PASSWORD = "password"

API_URL = "http://localhost:8000/api/ingest"
COURSE_ID = "EEE_F111"

# Sample PDFs to test (start with smaller ones)
test_pdfs = [
    ("Electric hybrid problem.pdf", "Introduction to Hybrid and Electric vehicles"),
    ("Prius problem.pdf", "Hybrid vehicle topology")
]

def clear_materials_nodes():
    """Delete all Materials nodes from Neo4j"""
    driver = GraphDatabase.driver(NEO4J_URI, auth=(NEO4J_USER, NEO4J_PASSWORD))
    
    try:
        with driver.session() as session:
            result = session.run("""
                MATCH (n:EEE_F111:Materials)
                DETACH DELETE n
                RETURN count(n) as deleted
            """)
            deleted = result.single()["deleted"]
            print(f"✅ Deleted {deleted} Materials nodes")
    finally:
        driver.close()

def ingest_pdf(pdf_name: str, topic: str):
    """Ingest a single PDF"""
    pdf_path = rf"C:\Users\f2019\Documents\flexible-graphrag\courses\EEE-F111\materials\{pdf_name}"
    
    payload = {
        "paths": [pdf_path],
        "data_source": "filesystem",
        "course_label": COURSE_ID,
        "course_graph_type": "Materials",
        "parent_topic": topic
    }
    
    print(f"\n📄 Ingesting: {pdf_name}")
    print(f"   Topic: {topic}")
    
    try:
        response = requests.post(API_URL, json=payload, timeout=300)
        if response.status_code == 200:
            print(f"   ✅ Started processing")
            return True
        else:
            print(f"   ❌ Failed: {response.status_code}")
            return False
    except Exception as e:
        print(f"   ❌ Error: {e}")
        return False

def main():
    print("="*80)
    print("CLEAR AND RE-INGEST WITH IMPROVED EXTRACTION")
    print("="*80)
    
    # Step 1: Clear existing Materials nodes
    print("\n📋 Step 1: Clearing existing Materials nodes...")
    clear_materials_nodes()
    
    # Step 2: Wait for backend to be ready
    print("\n⏳ Waiting 5 seconds for backend to be ready...")
    time.sleep(5)
    
    # Step 3: Ingest test PDFs
    print(f"\n📋 Step 2: Ingesting {len(test_pdfs)} test PDFs...")
    success_count = 0
    
    for pdf_name, topic in test_pdfs:
        if ingest_pdf(pdf_name, topic):
            success_count += 1
        
        # Wait between PDFs
        if pdf_name != test_pdfs[-1][0]:
            print("   ⏳ Waiting 60 seconds before next PDF...")
            time.sleep(60)
    
    # Summary
    print(f"\n{'='*80}")
    print("SUMMARY")
    print(f"{'='*80}")
    print(f"Cleared: All Materials nodes")
    print(f"Ingested: {success_count}/{len(test_pdfs)} PDFs")
    print()
    print("📊 Check results:")
    print("   python verify_knowledge_graph.py")

if __name__ == "__main__":
    main()
