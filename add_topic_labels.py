"""
Add TOPIC labels to main topic nodes in Neo4j for clean Overview visualization
"""
import sys
sys.path.append(r'C:\Users\f2019\Documents\flexible-graphrag\flexible-graphrag')

from llama_index.graph_stores.neo4j import Neo4jPropertyGraphStore

# Initialize Neo4j connection
graph_store = Neo4jPropertyGraphStore(
    username="neo4j",
    password="password",
    url="bolt://localhost:7687",
    database="neo4j"
)

print("Adding TOPIC labels to main topic nodes in EEE_F111:Overview...")

# Add TOPIC label to nodes that are main topics (not Contact Hours, papers, slides, etc.)
# Main topics have descriptive names and come from the handout structure
query = """
MATCH (n:EEE_F111:Overview)
WHERE NOT n:__Chunk__
  AND n.name IS NOT NULL
  AND size(n.name) > 20
  AND NOT n.name STARTS WITH 'Contact Hour'
  AND NOT n.name CONTAINS 'paper'
  AND NOT n.name CONTAINS 'Slide'
  AND NOT n.name CONTAINS 'Chapter'
  AND NOT n.name CONTAINS 'fundamental'
  AND NOT n.name CONTAINS 'modelling'
  AND NOT n.name CONTAINS 'BMS'
  AND NOT n.name CONTAINS 'Sizing'
  AND NOT n.name CONTAINS 'Comparison'
  AND NOT n.name CONTAINS 'Electric Motor'
  AND NOT n.name CONTAINS 'Teams'
  AND NOT n.name CONTAINS 'Sheet'
SET n:TOPIC
RETURN n.name as topic_name, labels(n) as labels
ORDER BY topic_name
"""

result = graph_store.structured_query(query)

print(f"\n✓ Added TOPIC label to {len(result)} nodes:")
for row in result:
    print(f"  - {row['topic_name']}")
    print(f"    Labels: {row['labels']}")

print("\n✓ Done! Refresh your browser to see only TOPIC nodes.")
