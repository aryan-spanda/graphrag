"""
LLM-based Materials Mapper

Automatically maps PDF files to Overview topics using LLM analysis.
No manual materials-mapping.json required!

The LLM reads:
1. PDF filenames and optionally first page content
2. Overview topic names from Neo4j
3. Makes intelligent mapping decisions
"""
import json
import sys
from pathlib import Path
from neo4j import GraphDatabase
from typing import Dict, List
import PyPDF2
import google.generativeai as genai
import os
from dotenv import load_dotenv
from difflib import SequenceMatcher
import time

# Load environment variables from .env file
load_dotenv()


def get_overview_topics(course_id: str) -> List[Dict[str, str]]:
    """Get all Overview topics from Neo4j with descriptions"""
    driver = GraphDatabase.driver('bolt://localhost:7687', auth=('neo4j', 'password'))
    session = driver.session(database='neo4j')
    
    query = f"""
    MATCH (n:{course_id}:Overview:TOPIC)
    RETURN n.name as topic_name, n.description as description, n.order as order
    ORDER BY n.order
    """
    
    result = session.run(query)
    topics = [
        {
            'name': record['topic_name'],
            'description': record.get('description', ''),
            'order': record['order']
        }
        for record in result
    ]
    
    session.close()
    driver.close()
    
    return topics


def fuzzy_match_pdfs_to_topics(
    pdf_files: List[Path],
    topics: List[Dict[str, str]]
) -> Dict[str, List[str]]:
    """
    Fallback: Use fuzzy string matching to map PDFs to topics
    """
    def similarity(a: str, b: str) -> float:
        return SequenceMatcher(None, a.lower(), b.lower()).ratio()
    
    print("   Using fuzzy string matching (LLM unavailable)...")
    
    materials_mapping = {topic['name']: [] for topic in topics}
    
    for pdf_path in pdf_files:
        pdf_name = pdf_path.name
        clean_name = pdf_name.replace('.pdf', '').replace('_', ' ').replace('-', ' ')
        
        # Calculate similarity with each topic
        scores = [(topic['name'], similarity(clean_name, topic['name'])) for topic in topics]
        best_match = max(scores, key=lambda x: x[1])
        
        if best_match[1] >= 0.3:  # Minimum threshold
            materials_mapping[best_match[0]].append(pdf_name)
            print(f"   ✓ {pdf_name} → {best_match[0]} (confidence: {best_match[1]:.2f})")
        else:
            # Default to first relevant topic based on keywords
            print(f"   ⚠ {pdf_name} → Low confidence, needs manual review")
    
    # Remove empty mappings
    return {k: v for k, v in materials_mapping.items() if v}


def fuzzy_match_pdfs_to_topics(
    pdf_files: List[Path],
    topics: List[Dict[str, str]]
) -> Dict[str, List[str]]:
    """
    Fallback: Use fuzzy string matching to map PDFs to topics
    """
    def similarity(a: str, b: str) -> float:
        return SequenceMatcher(None, a.lower(), b.lower()).ratio()
    
    print("   Using fuzzy string matching (LLM unavailable)...")
    
    materials_mapping = {topic['name']: [] for topic in topics}
    
    for pdf_path in pdf_files:
        pdf_name = pdf_path.name
        clean_name = pdf_name.replace('.pdf', '').replace('_', ' ').replace('-', ' ')
        
        # Calculate similarity with each topic
        scores = [(topic['name'], similarity(clean_name, topic['name'])) for topic in topics]
        best_match = max(scores, key=lambda x: x[1])
        
        if best_match[1] >= 0.3:  # Minimum threshold
            materials_mapping[best_match[0]].append(pdf_name)
            print(f"   ✓ {pdf_name} → {best_match[0]} (confidence: {best_match[1]:.2f})\")")
        else:
            # Default to first relevant topic based on keywords
            print(f"   ⚠ {pdf_name} → Low confidence, needs manual review")
    
    # Remove empty mappings
    return {k: v for k, v in materials_mapping.items() if v}


def extract_pdf_context(pdf_path: Path, max_chars: int = 2000) -> str:
    """Extract first page text from PDF for context"""
    try:
        with open(pdf_path, 'rb') as file:
            pdf_reader = PyPDF2.PdfReader(file)
            if len(pdf_reader.pages) > 0:
                first_page = pdf_reader.pages[0].extract_text()
                return first_page[:max_chars]
    except Exception as e:
        print(f"   ⚠️  Could not extract text from {pdf_path.name}: {e}")
    
    return ""


def map_pdfs_with_llm(
    pdf_files: List[Path],
    topics: List[Dict[str, str]],
    use_pdf_content: bool = True
) -> Dict[str, List[str]]:
    """
    Use Gemini LLM to map PDF files to topics
    
    Args:
        pdf_files: List of PDF file paths
        topics: List of topic dictionaries with name, description
        use_pdf_content: Whether to extract and analyze PDF content (slower but more accurate)
    
    Returns:
        Dictionary mapping topic names to list of PDF filenames
    """
    # Configure Gemini
    api_key = os.getenv('GEMINI_API_KEY')
    if not api_key:
        print("❌ GEMINI_API_KEY environment variable not set")
        return {}
    
    genai.configure(api_key=api_key)
    
    # Prepare PDF information
    pdf_info = []
    for pdf_path in pdf_files:
        info = {
            'filename': pdf_path.name,
            'path': str(pdf_path)
        }
        
        if use_pdf_content:
            print(f"   📄 Extracting content from: {pdf_path.name}")
            info['content_preview'] = extract_pdf_context(pdf_path)
        
        pdf_info.append(info)
    
    # Prepare topic information
    topic_list = "\n".join([
        f"- {t['name']}: {t.get('description', 'No description')}"
        for t in topics
    ])
    
    # Build prompt
    prompt = f"""You are an expert at analyzing course materials and mapping them to topics.

**Available Topics:**
{topic_list}

**PDF Files to Map:**
"""
    
    for pdf in pdf_info:
        prompt += f"\n{pdf['filename']}"
        if 'content_preview' in pdf and pdf['content_preview']:
            prompt += f"\nContent preview: {pdf['content_preview'][:500]}..."
        prompt += "\n---"
    
    prompt += """

**Task:**
For each PDF file, determine which topic it belongs to based on:
1. Filename (may contain abbreviations or keywords)
2. Content preview (if available)
3. Topic descriptions

**Domain Knowledge - Common Abbreviations:**
- BMS = Battery Management System → Battery energy storage system
- FCEV = Fuel Cell Electric Vehicle → Fuel cell vehicles
- EHV = Electric Hybrid Vehicle → Introduction to Hybrid and Electric vehicles OR Hybrid vehicle topology
- HEV = Hybrid Electric Vehicle → Hybrid vehicle topology
- Ultracapacitors = Energy storage device → Battery energy storage system OR Energy storage systems
- Prius = Toyota hybrid vehicle model → Hybrid vehicle topology

**Rules:**
- Each PDF must map to exactly ONE topic
- Use the EXACT topic name from the list
- Expand abbreviations based on domain knowledge above
- Consider the educational context - group related materials together
- If a PDF clearly doesn't fit any topic, assign it to the most related one
- Base decisions on actual content when available, not just filenames
- Problem sets and papers should go to their most relevant technical topic

**Output Format (JSON only, no markdown):**
{
  "Topic Name 1": ["file1.pdf", "file2.pdf"],
  "Topic Name 2": ["file3.pdf"],
  ...
}
"""
    
    print("\n🤖 Asking Gemini to analyze and map materials...")
    
    try:
        # Call Gemini with retry - use model from env or default
        model_name = os.getenv('GEMINI_MODEL', 'gemini-2.0-flash-exp')
        model = genai.GenerativeModel(model_name)
        
        full_prompt = "You are an expert educational content analyzer. Return only valid JSON.\n\n" + prompt
        
        response = model.generate_content(
            full_prompt,
            generation_config=genai.types.GenerationConfig(
                temperature=0.3,  # Lower temperature for more consistent mapping
                max_output_tokens=4096,
            )
        )
        
        # Parse response
        result_text = response.text.strip()
        
    except Exception as e:
        error_msg = str(e)
        if '429' in error_msg or 'quota' in error_msg.lower():
            print(f"   ⚠️  Rate limit exceeded. Falling back to fuzzy matching...")
            return fuzzy_match_pdfs_to_topics(pdf_files, topics)
        else:
            print(f"   ⚠️  LLM error: {e}")
            print(f"   Falling back to fuzzy matching...")
            return fuzzy_match_pdfs_to_topics(pdf_files, topics)
    
    # Continue with original parsing logic
    result_text = result_text
    
    # Remove markdown code blocks if present
    if result_text.startswith("```json"):
        result_text = result_text[7:]
    if result_text.startswith("```"):
        result_text = result_text[3:]
    if result_text.endswith("```"):
        result_text = result_text[:-3]
    
    result_text = result_text.strip()
    
    try:
        mapping = json.loads(result_text)
        return mapping
    except json.JSONDecodeError as e:
        print(f"❌ Failed to parse LLM response as JSON: {e}")
        print(f"Response: {result_text}")
        return {}


def generate_mapping_with_llm(
    course_id: str,
    materials_dir: Path,
    output_file: Path,
    use_pdf_content: bool = True
):
    """
    Generate materials-mapping.json using LLM analysis
    
    Args:
        course_id: Course identifier
        materials_dir: Path to materials directory
        output_file: Path to save materials-mapping.json
        use_pdf_content: Whether to analyze PDF content (more accurate but slower)
    """
    
    print(f"\n{'='*80}")
    print(f"LLM-BASED MATERIALS MAPPING FOR: {course_id}")
    print(f"{'='*80}\n")
    
    # Verify Gemini API key
    if not os.getenv('GEMINI_API_KEY'):
        print("❌ GEMINI_API_KEY environment variable not set")
        print("   Please set it with: $env:GEMINI_API_KEY='your-key'")
        return
    
    # Get Overview topics from Neo4j
    print("📖 Loading Overview topics from Neo4j...")
    topics = get_overview_topics(course_id)
    
    if not topics:
        print(f"❌ No Overview topics found for course {course_id}")
        print("   Run restructure_graph.py first to create Overview graph")
        return
    
    print(f"✅ Found {len(topics)} topics:")
    for topic in topics:
        print(f"   {topic['order']}. {topic['name']}")
    
    # Scan materials directory
    print(f"\n📁 Scanning materials directory: {materials_dir}")
    pdf_files = list(materials_dir.glob("*.pdf"))
    
    if not pdf_files:
        print(f"❌ No PDF files found in {materials_dir}")
        return
    
    print(f"✅ Found {len(pdf_files)} PDF files")
    
    # Use LLM to map PDFs to topics
    print(f"\n🤖 Using LLM to analyze materials...")
    print(f"   Content analysis: {'ENABLED' if use_pdf_content else 'DISABLED (filename only)'}")
    
    materials_mapping = map_pdfs_with_llm(pdf_files, topics, use_pdf_content)
    
    if not materials_mapping:
        print("❌ LLM mapping failed")
        return
    
    # Validate mapping
    print("\n📊 LLM Mapping Results:\n")
    total_mapped = 0
    for topic_name, files in materials_mapping.items():
        print(f"📌 {topic_name}:")
        for filename in files:
            print(f"   ✓ {filename}")
        total_mapped += len(files)
    
    # Check for unmapped PDFs
    all_mapped_files = set()
    for files in materials_mapping.values():
        all_mapped_files.update(files)
    
    all_pdf_names = {pdf.name for pdf in pdf_files}
    unmapped = all_pdf_names - all_mapped_files
    
    # Create output structure
    output_data = {
        "course_id": course_id,
        "materials_mapping": materials_mapping,
        "unmapped_materials": list(unmapped) if unmapped else [],
        "mapping_method": "llm_analysis",
        "content_analyzed": use_pdf_content,
        "notes": "Auto-generated by LLM-based analysis. Review mappings before processing."
    }
    
    # Save to file
    with open(output_file, 'w', encoding='utf-8') as f:
        json.dump(output_data, f, indent=2, ensure_ascii=False)
    
    print(f"\n{'='*80}")
    print(f"SUMMARY")
    print(f"{'='*80}")
    print(f"Topics with materials: {len(materials_mapping)}")
    print(f"Mapped PDFs: {total_mapped}")
    print(f"Unmapped PDFs: {len(unmapped)}")
    print(f"\n✅ Saved to: {output_file}")
    
    if unmapped:
        print(f"\n⚠️  Warning: {len(unmapped)} PDFs were not mapped:")
        for pdf in unmapped:
            print(f"   - {pdf}")
    
    print(f"\n💡 Next steps:")
    print(f"   1. Review {output_file} to verify mappings")
    print(f"   2. Run: python scripts/setup/process_all_materials.py {course_id}")
    print()


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage: python llm_materials_mapper.py <COURSE_ID> [--no-content]")
        print('Example: python llm_materials_mapper.py EEE_F111')
        print('         python llm_materials_mapper.py EEE_F111 --no-content  # Faster, filename-only')
        sys.exit(1)
    
    course_id = sys.argv[1]
    use_pdf_content = '--no-content' not in sys.argv
    
    # Paths - use actual courses directory
    courses_base = Path("C:/Users/f2019/Documents/flexible-graphrag/courses")
    # Convert course_id to folder name (EEE_F111 -> EEE-F111)
    course_folder = course_id.replace('_', '-')
    courses_path = courses_base / course_folder
    materials_dir = courses_path / "materials"
    output_file = courses_path / "materials-mapping.json"
    
    # Validate paths
    if not courses_path.exists():
        print(f"❌ Course directory not found: {courses_path}")
        sys.exit(1)
    
    if not materials_dir.exists():
        print(f"❌ Materials directory not found: {materials_dir}")
        sys.exit(1)
    
    # Generate mapping using LLM
    generate_mapping_with_llm(course_id, materials_dir, output_file, use_pdf_content)
