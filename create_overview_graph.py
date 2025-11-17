"""
Create main Overview topics from course handout using LLM
This script extracts main topics from the course handout and creates a clean Overview graph
with proper prerequisite relationships
"""
from neo4j import GraphDatabase
import google.generativeai as genai
import os
from dotenv import load_dotenv
import json
from pathlib import Path
from docx import Document
import PyPDF2

# Load .env from flexible-graphrag subdirectory
env_path = os.path.join(os.path.dirname(__file__), 'flexible-graphrag', '.env')
load_dotenv(env_path)

NEO4J_URI = "bolt://localhost:7687"
NEO4J_USER = "neo4j"
NEO4J_PASSWORD = "password"
COURSE_LABEL = "EEE_F111"
GRAPH_TYPE = "Overview"

GOOGLE_API_KEY = os.getenv("GOOGLE_API_KEY")


def extract_text_from_docx(file_path):
    """Extract text from DOCX file"""
    doc = Document(file_path)
    text = []
    
    for paragraph in doc.paragraphs:
        if paragraph.text.strip():
            text.append(paragraph.text)
    
    # Also extract from tables
    for table in doc.tables:
        for row in table.rows:
            row_text = [cell.text.strip() for cell in row.cells if cell.text.strip()]
            if row_text:
                text.append(" | ".join(row_text))
    
    return "\n".join(text)


def extract_text_from_pdf(file_path):
    """Extract text from PDF file"""
    text = []
    with open(file_path, 'rb') as file:
        pdf_reader = PyPDF2.PdfReader(file)
        for page in pdf_reader.pages:
            text.append(page.extract_text())
    return "\n".join(text)


def get_handout_content(course_path):
    """Get text content from course handout"""
    handout_dir = Path(course_path) / "handouts"
    
    if not handout_dir.exists():
        raise FileNotFoundError(f"Handouts directory not found: {handout_dir}")
    
    # Look for handout files
    docx_files = list(handout_dir.glob("*.docx"))
    pdf_files = list(handout_dir.glob("*.pdf"))
    
    # Filter out temporary files
    docx_files = [f for f in docx_files if not f.name.startswith("~$")]
    
    if docx_files:
        print(f"📄 Reading handout: {docx_files[0].name}")
        return extract_text_from_docx(docx_files[0])
    elif pdf_files:
        print(f"📄 Reading handout: {pdf_files[0].name}")
        return extract_text_from_pdf(pdf_files[0])
    else:
        raise FileNotFoundError(f"No handout files found in {handout_dir}")


def get_main_topics_with_prereqs(handout_content):
    """Use LLM to extract main topics and infer prerequisites from handout"""
    if not GOOGLE_API_KEY:
        raise ValueError("GOOGLE_API_KEY not found in environment. Please check your .env file.")
    
    genai.configure(api_key=GOOGLE_API_KEY)
    model = genai.GenerativeModel('gemini-2.5-flash')
    
    prompt = f"""You are analyzing a course handout for Electric and Hybrid Vehicles (EEE_F111).

Course Handout Content:
{handout_content[:8000]}

Task:
1. Extract the 8-12 MAIN topics from the course content/syllabus section
2. For each topic, infer which other topics are prerequisites (what must be learned first)
3. Provide a short description for each topic

Return ONLY a valid JSON array with this structure (no markdown, no code blocks):
[
  {{
    "name": "Topic Name",
    "description": "Brief description of what this topic covers",
    "prerequisites": ["Topic Name 1", "Topic Name 2"]
  }}
]

Guidelines:
- Keep topic names concise (2-5 words), matching the handout terminology
- Merge duplicate/similar topics
- Prerequisites should be topics from your list that logically come before this one
- A topic can have 0-3 prerequisites
- Ensure prerequisite names EXACTLY match the topic names you define
- Focus on main course topics, not assignments or administrative details
"""

    response = model.generate_content(prompt)
    response_text = response.text
    
    # Remove markdown code blocks if present
    response_text = response_text.replace('```json', '').replace('```', '').strip()
    
    # Extract JSON from response
    json_start = response_text.find('[')
    json_end = response_text.rfind(']') + 1
    json_text = response_text[json_start:json_end]
    
    topics = json.loads(json_text)
    return topics


def clear_existing_overview(session):
    """Remove all existing Overview nodes and relationships"""
    result = session.run(f"""
        MATCH (n:`{COURSE_LABEL}`:`{GRAPH_TYPE}`)
        DETACH DELETE n
        RETURN count(n) as deleted
    """)
    deleted = result.single()['deleted']
    print(f"🗑️  Removed {deleted} existing Overview nodes\n")


def create_topic_nodes(session, topics):
    """Create main topic nodes"""
    print("📝 Creating main topic nodes...\n")
    
    for i, topic in enumerate(topics, 1):
        session.run(f"""
            CREATE (n:`{COURSE_LABEL}`:`{GRAPH_TYPE}`)
            SET n.name = $name,
                n.description = $description,
                n.topic_order = $order
            RETURN n
        """, name=topic['name'], 
             description=topic['description'],
             order=i)
        
        print(f"  ✓ {i}. {topic['name']}")
    
    print(f"\n✅ Created {len(topics)} main topics")


def create_prerequisite_relationships(session, topics):
    """Create prerequisite relationships between topics"""
    print("\n🔗 Creating prerequisite relationships...\n")
    
    rel_count = 0
    for topic in topics:
        if not topic['prerequisites']:
            continue
            
        for prereq_name in topic['prerequisites']:
            result = session.run(f"""
                MATCH (prereq:`{COURSE_LABEL}`:`{GRAPH_TYPE}` {{name: $prereq_name}})
                MATCH (topic:`{COURSE_LABEL}`:`{GRAPH_TYPE}` {{name: $topic_name}})
                CREATE (prereq)-[r:PREREQUISITE_FOR]->(topic)
                RETURN prereq.name as from, topic.name as to
            """, prereq_name=prereq_name, topic_name=topic['name'])
            
            record = result.single()
            if record:
                print(f"  ✓ {record['from']} → {record['to']}")
                rel_count += 1
    
    print(f"\n✅ Created {rel_count} prerequisite relationships")


def main():
    print("🎓 Creating Main Topics Overview for EEE_F111\n")
    print("=" * 60 + "\n")
    
    # Get course path - script is in root, courses folder is sibling
    course_path = Path(__file__).parent / "courses" / COURSE_LABEL.replace("_", "-")
    
    if not course_path.exists():
        print(f"❌ Course directory not found: {course_path}")
        return
    
    # Extract handout content
    print("📚 Reading course handout...\n")
    handout_content = get_handout_content(course_path)
    print(f"✓ Extracted {len(handout_content)} characters\n")
    
    # Get structured topics from LLM
    print("🤖 Analyzing handout with LLM...\n")
    topics = get_main_topics_with_prereqs(handout_content)
    
    print(f"📋 Extracted {len(topics)} main topics:\n")
    for i, topic in enumerate(topics, 1):
        prereqs = ", ".join(topic['prerequisites']) if topic['prerequisites'] else "None"
        print(f"{i}. {topic['name']}")
        print(f"   Prerequisites: {prereqs}")
        print()
    
    # Confirm before proceeding
    confirm = input("\nProceed with creating this structure in Neo4j? (y/n): ")
    if confirm.lower() != 'y':
        print("Cancelled")
        return
    
    # Connect to Neo4j and create structure
    driver = GraphDatabase.driver(NEO4J_URI, auth=(NEO4J_USER, NEO4J_PASSWORD))
    
    with driver.session() as session:
        # Clear existing overview
        clear_existing_overview(session)
        
        # Create nodes
        create_topic_nodes(session, topics)
        
        # Create relationships
        create_prerequisite_relationships(session, topics)
    
    driver.close()
    
    print("\n" + "=" * 60)
    print("🎉 Overview graph created successfully!")
    print(f"🌐 View at: http://localhost:3000/courses/{COURSE_LABEL}")
    print(f"📊 Total topics: {len(topics)}")


if __name__ == "__main__":
    main()
