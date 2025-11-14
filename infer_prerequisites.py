"""
Use LLM to automatically infer prerequisite relationships between course topics
"""
import sys
import os
sys.path.append(r'C:\Users\f2019\Documents\flexible-graphrag\flexible-graphrag')

from llama_index.graph_stores.neo4j import Neo4jPropertyGraphStore
import google.generativeai as genai
from dotenv import load_dotenv

# Load .env from flexible-graphrag directory
env_path = os.path.join(os.path.dirname(__file__), "flexible-graphrag", ".env")
load_dotenv(env_path)

# Initialize connections
graph_store = Neo4jPropertyGraphStore(
    username="neo4j",
    password="password",
    url="bolt://localhost:7687",
    database="neo4j"
)

# Configure Gemini
genai.configure(api_key=os.getenv("GOOGLE_API_KEY"))
llm = genai.GenerativeModel('models/gemini-2.5-flash')

print("Fetching topics from EEE_F111:Overview...")

# Get all topic nodes
query = """
MATCH (n:EEE_F111:Overview:TOPIC)
WHERE NOT n:SUB_TOPIC
RETURN n.name as topic_name
ORDER BY topic_name
"""

result = graph_store.structured_query(query)
topics = [row['topic_name'] for row in result]

print(f"\nFound {len(topics)} topics:")
for i, topic in enumerate(topics, 1):
    print(f"  {i}. {topic}")

# Use LLM to determine prerequisite relationships
print("\n🤖 Using LLM to infer prerequisite relationships...")

prompt = f"""You are analyzing course topics for "Hybrid and Electric Vehicles" course.

Topics:
{chr(10).join(f'{i+1}. {topic}' for i, topic in enumerate(topics))}

Task: Determine the logical learning path and prerequisite relationships.
For each topic, identify which OTHER topics (if any) should be learned BEFORE it.

Rules:
- Foundational/introductory topics have no prerequisites
- More advanced topics build on earlier concepts
- Consider typical engineering course progression
- Battery and Fuel cell can be parallel tracks (both depend on energy storage)

Return ONLY a JSON array of prerequisite relationships in this exact format:
[
  {{"from": "Introduction to Hybrid and Electric vehicles", "to": "Power train components"}},
  {{"from": "Power train components", "to": "Principles of Electric Machines"}}
]

If a topic has no prerequisites, don't include it as a "to" without a "from".
Return valid JSON only, no explanations."""

response = llm.generate_content(prompt)
relationships_text = response.text.strip()

# Extract JSON from response
import json
import re

# Try to find JSON array in the response
json_match = re.search(r'\[.*\]', relationships_text, re.DOTALL)
if json_match:
    relationships_json = json_match.group(0)
    relationships = json.loads(relationships_json)
    
    print(f"\n✓ LLM identified {len(relationships)} prerequisite relationships:")
    
    # Create relationships in Neo4j
    created_count = 0
    for rel in relationships:
        from_topic = rel['from']
        to_topic = rel['to']
        
        create_query = """
        MATCH (from_node:EEE_F111:Overview:TOPIC {name: $from_topic})
        MATCH (to_node:EEE_F111:Overview:TOPIC {name: $to_topic})
        WHERE NOT from_node:SUB_TOPIC AND NOT to_node:SUB_TOPIC
        MERGE (from_node)-[r:PREREQUISITE_FOR]->(to_node)
        SET r.created_by = 'llm_inference'
        SET r.created_at = datetime()
        RETURN from_node.name as from, to_node.name as to
        """
        
        result = graph_store.structured_query(
            create_query,
            param_map={"from_topic": from_topic, "to_topic": to_topic}
        )
        
        if result:
            created_count += 1
            print(f"  ✓ {from_topic} → {to_topic}")
    
    print(f"\n✅ Created {created_count} prerequisite relationships!")
    print("\n🔄 Refresh your browser to see the prerequisite arrows!")
else:
    print("❌ Could not parse LLM response as JSON")
    print(f"Response: {relationships_text}")
