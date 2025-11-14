"""
Knowledge Graph Generator
Automatically generates knowledge graphs from course handouts using Google Gemini AI.
"""

import google.generativeai as genai
from typing import Dict, List
import json
from pathlib import Path
import sys
import os

# Add parent directory to path to import HandoutExtractor
sys.path.append(str(Path(__file__).parent))

try:
    from inference import HandoutExtractor
except ImportError:
    # Fallback: create a simple extractor if inference.py doesn't exist
    import PyPDF2
    from docx import Document
    
    class HandoutExtractor:
        @staticmethod
        def extract_text(file_path: str) -> str:
            """Extract text from PDF, DOCX, or TXT file."""
            file_path = Path(file_path)
            
            if file_path.suffix.lower() == '.pdf':
                return HandoutExtractor.extract_from_pdf(str(file_path))
            elif file_path.suffix.lower() == '.docx':
                return HandoutExtractor.extract_from_docx(str(file_path))
            elif file_path.suffix.lower() == '.txt':
                return HandoutExtractor.extract_from_txt(str(file_path))
            else:
                raise ValueError(f"Unsupported file format: {file_path.suffix}")
        
        @staticmethod
        def extract_from_pdf(file_path: str) -> str:
            """Extract text from PDF file."""
            with open(file_path, 'rb') as file:
                reader = PyPDF2.PdfReader(file)
                text = ""
                for page in reader.pages:
                    text += page.extract_text() + "\n"
                return text
        
        @staticmethod
        def extract_from_docx(file_path: str) -> str:
            """Extract text from DOCX file."""
            doc = Document(file_path)
            text = ""
            for paragraph in doc.paragraphs:
                text += paragraph.text + "\n"
            return text
        
        @staticmethod
        def extract_from_txt(file_path: str) -> str:
            """Extract text from TXT file."""
            with open(file_path, 'r', encoding='utf-8') as file:
                return file.read()


class KnowledgeGraphGenerator:
    """Generate knowledge graphs from course handouts using AI."""
    
    def __init__(self, api_key: str):
        """
        Initialize the generator with Gemini API key.
        
        Args:
            api_key: Google Gemini API key
        """
        genai.configure(api_key=api_key)
        self.model = genai.GenerativeModel('gemini-2.5-flash')  # or another available model
    
    def generate_from_handout(
        self, 
        handout_path: str, 
        course_name: str, 
        course_id: str,
        max_chars: int = 30000
    ) -> Dict:
        """
        Generate a knowledge graph from a course handout.
        
        Args:
            handout_path: Path to PDF/DOCX/TXT file
            course_name: Display name (e.g., "EEE F111: Electrical Sciences")
            course_id: Unique ID (e.g., "eee_f111")
            max_chars: Maximum characters to send to AI (default: 30000)
        
        Returns:
            Dict with nodes, edges, and clusters in the format expected by the backend
        """
        print(f"📄 Extracting text from {handout_path}...")
        
        # Extract text from handout
        text = HandoutExtractor.extract_text(handout_path)
        
        print(f"✅ Extracted {len(text)} characters")
        
        # Truncate if too long (Gemini has token limits)
        if len(text) > max_chars:
            print(f"⚠️  Truncating to {max_chars} characters...")
            text = text[:max_chars] + "\n\n[Document truncated due to length...]"
        
        # Create prompt for LLM
        prompt = self._build_prompt(text, course_name)
        
        print(f"🤖 Sending to Gemini AI for analysis...")
        
        # Generate graph structure
        response = self.model.generate_content(
            prompt,
            generation_config=genai.types.GenerationConfig(
                temperature=0.3,  # Lower = more consistent/deterministic
                top_p=0.95,
                top_k=40,
            )
        )
        
        print(f"✅ Received response from AI")
        
        # Parse JSON from response
        graph_data = self._parse_response(response.text)
        
        # Add course metadata
        graph_data['id'] = course_id
        graph_data['name'] = course_name
        
        print(f"✅ Generated {len(graph_data.get('nodes', []))} topics")
        print(f"✅ Generated {len(graph_data.get('edges', []))} prerequisite relationships")
        
        return graph_data
    
    def _build_prompt(self, text: str, course_name: str) -> str:
        """Build the prompt for the LLM."""
        return f"""You are an expert educational AI that analyzes course materials and creates knowledge graphs for learning.

Given the following course handout for "{course_name}", extract:

1. **Topics**: Main concepts/topics taught in the course (aim for 8-20 topics)
2. **Prerequisites**: For each topic, identify which OTHER topics from THIS course must be learned FIRST
3. **Clusters**: Group related topics into 3-5 thematic categories
4. **Descriptions**: Write a 1-2 sentence description for each topic

CRITICAL RULES:
- Only include topics that are EXPLICITLY mentioned or clearly implied in the handout
- Prerequisites must be OTHER topics from THIS course (not external courses or general knowledge)
- If a topic has no prerequisites within this course, set prerequisites to an empty array []
- Topics with no prerequisites are "starting points" where students should begin
- Use clear, concise topic names (2-6 words each)
- Topic IDs must be lowercase with underscores (e.g., "basic_circuits", "ac_analysis")
- Each edge must have a corresponding entry in the nodes' prerequisites array

Return ONLY valid JSON in this EXACT format (no markdown, no code blocks, no explanation):

{{
  "nodes": [
    {{
      "id": "topic_id",
      "label": "Topic Display Name",
      "description": "Brief 1-2 sentence description of what this topic covers and why it matters.",
      "group": "Category Name",
      "prerequisites": ["prerequisite_topic_id"]
    }}
  ],
  "edges": [
    {{
      "from": "prerequisite_topic_id",
      "to": "dependent_topic_id",
      "type": "prerequisite"
    }}
  ],
  "clusters": {{
    "Category1": ["topic_id1", "topic_id2"],
    "Category2": ["topic_id3", "topic_id4"]
  }}
}}

COURSE HANDOUT TEXT:
{text}

Generate the knowledge graph JSON now:"""
    
    def _parse_response(self, response_text: str) -> Dict:
        """Extract and validate JSON from LLM response."""
        # Remove markdown code blocks if present
        response_text = response_text.strip()
        
        # Remove ```json or ``` markers
        if response_text.startswith("```json"):
            response_text = response_text[7:]
        elif response_text.startswith("```"):
            response_text = response_text[3:]
        
        if response_text.endswith("```"):
            response_text = response_text[:-3]
        
        response_text = response_text.strip()
        
        # Parse JSON
        try:
            graph_data = json.loads(response_text)
            
            # Validate required fields
            if 'nodes' not in graph_data or 'edges' not in graph_data or 'clusters' not in graph_data:
                raise ValueError("Missing required fields: nodes, edges, or clusters")
            
            # Ensure all nodes have required fields
            for node in graph_data['nodes']:
                if 'id' not in node or 'label' not in node:
                    raise ValueError(f"Node missing required fields: {node}")
                
                # Add default values if missing
                if 'description' not in node:
                    node['description'] = f"Learn about {node['label']}"
                if 'group' not in node:
                    node['group'] = "General"
                if 'prerequisites' not in node:
                    node['prerequisites'] = []
            
            return graph_data
            
        except json.JSONDecodeError as e:
            print(f"❌ Failed to parse JSON: {e}")
            print(f"Response preview: {response_text[:500]}...")
            raise ValueError("LLM did not return valid JSON. Please try again.")
    
    def save_graph(self, graph_data: Dict, output_path: str):
        """Save generated graph to JSON file."""
        output_path = Path(output_path)
        output_path.parent.mkdir(parents=True, exist_ok=True)
        
        with open(output_path, 'w', encoding='utf-8') as f:
            json.dump(graph_data, f, indent=2, ensure_ascii=False)
        
        print(f"✅ Knowledge graph saved to {output_path}")


# Example Usage
if __name__ == "__main__":
    import sys
    
    # Get API key from environment or command line
    api_key = os.getenv("GEMINI_API_KEY")
    
    if not api_key:
        print("❌ Error: GEMINI_API_KEY environment variable not set")
        print("\nSet it with:")
        print('  Windows PowerShell: $env:GEMINI_API_KEY="your-api-key"')
        print('  Windows CMD: set GEMINI_API_KEY=your-api-key')
        print('  Linux/Mac: export GEMINI_API_KEY="your-api-key"')
        sys.exit(1)
    
    # Example usage
    print("=" * 60)
    print("Knowledge Graph Generator - Example Usage")
    print("=" * 60)
    
    # Initialize generator
    generator = KnowledgeGraphGenerator(api_key)
    
    # You can customize these values
    handout_path = input("\nEnter path to handout (PDF/DOCX/TXT): ").strip()
    course_name = input("Enter course name (e.g., 'MATH 101: Calculus'): ").strip()
    course_id = input("Enter course ID (e.g., 'math_101'): ").strip().lower().replace(' ', '_')
    
    if not handout_path or not course_name or not course_id:
        print("❌ All fields are required!")
        sys.exit(1)
    
    try:
        # Generate graph from handout
        print("\n" + "=" * 60)
        graph_data = generator.generate_from_handout(
            handout_path=handout_path,
            course_name=course_name,
            course_id=course_id
        )
        
        # Save to courses directory
        output_path = f"backend/data/courses/{course_id}.json"
        generator.save_graph(graph_data, output_path)
        
        print("\n" + "=" * 60)
        print("✅ SUCCESS! Knowledge graph generated successfully!")
        print("=" * 60)
        print(f"\nCourse: {course_name}")
        print(f"Topics: {len(graph_data['nodes'])}")
        print(f"Prerequisites: {len(graph_data['edges'])}")
        print(f"Clusters: {len(graph_data['clusters'])}")
        print(f"\nSaved to: {output_path}")
        print("\nYou can now:")
        print("1. Start your backend: cd backend && python app.py")
        print("2. Start your frontend: cd frontend && npm start")
        print(f"3. View the course at: http://localhost:3000/course/{course_id}")
        
    except FileNotFoundError:
        print(f"❌ Error: File not found: {handout_path}")
        sys.exit(1)
    except Exception as e:
        print(f"❌ Error: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)
