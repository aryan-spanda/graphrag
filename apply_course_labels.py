"""
Apply course labels to existing Neo4j nodes
"""
import sys
import os
os.chdir(r'C:\Users\f2019\Documents\flexible-graphrag\flexible-graphrag')
sys.path.insert(0, r'C:\Users\f2019\Documents\flexible-graphrag\flexible-graphrag')

from neo4j_course_labels import add_course_labels_to_nodes
from factories import DatabaseFactory
from config import Settings, GraphDBType

# Create settings and graph store
settings = Settings()
graph_store = DatabaseFactory.create_graph_store(
    GraphDBType.NEO4J,
    settings.graph_db_config
)

print("Checking current nodes in Neo4j...")

# First, check what nodes exist  
# Use structured_query for Neo4j PropertyGraphStore
try:
    total_result = graph_store.structured_query("MATCH (n) RETURN count(n) as total")
    total_nodes = total_result[0]['total'] if total_result else 0
    print(f"\nTotal nodes in database: {total_nodes}")
except Exception as e:
    print(f"Error querying nodes: {e}")
    total_nodes = 0

if total_nodes == 0:
    print("\n❌ No nodes found in Neo4j. The ingestion may not have created graph nodes.")
    print("   This usually means:")
    print("   1. Knowledge graph extraction was skipped")
    print("   2. The document had no extractable entities")
    print("   3. There was an error during graph creation")
    sys.exit(1)

# Check if any nodes already have course labels
try:
    course_check = graph_store.structured_query("MATCH (n:EEE_F111) RETURN count(n) as count")
    existing_labeled = course_check[0]['count'] if course_check else 0

    if existing_labeled > 0:
        print(f"\n✅ Found {existing_labeled} nodes already labeled with :EEE_F111")
        overview_check = graph_store.structured_query("MATCH (n:EEE_F111:Overview) RETURN count(n) as count")
        overview_count = overview_check[0]['count'] if overview_check else 0
        print(f"   Overview nodes: {overview_count}")
    else:
        print(f"\n⚠️  No nodes have :EEE_F111 label yet. Applying labels now...")
        
        # Apply the course labels
        result = add_course_labels_to_nodes(graph_store, "EEE_F111", "Overview")
        print(f"\n✅ Applied labels to {result['updated_count']} nodes")
        print(f"✅ Added metadata to {result['metadata_count']} nodes")

    # Show node type distribution
    print("\nNode types in EEE_F111:Overview:")
    types_result = graph_store.structured_query("""
        MATCH (n:EEE_F111:Overview)
        WITH labels(n) as node_labels
        UNWIND node_labels as label
        WITH label
        WHERE label <> 'EEE_F111' AND label <> 'Overview'
        RETURN label, count(*) as count
        ORDER BY count DESC
    """)

    for row in types_result:
        print(f"  {row['label']}: {row['count']}")
except Exception as e:
    print(f"Error: {e}")

print("\n✅ Done! You can now query: MATCH (n:EEE_F111:Overview) RETURN n LIMIT 50")
