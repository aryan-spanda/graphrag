"""Check what nodes exist in Neo4j"""
import sys
import os
os.chdir(r'C:\Users\f2019\Documents\flexible-graphrag\flexible-graphrag')
sys.path.insert(0, r'C:\Users\f2019\Documents\flexible-graphrag\flexible-graphrag')

from factories import DatabaseFactory
from config import Settings, GraphDBType

settings = Settings()
graph_store = DatabaseFactory.create_graph_store(GraphDBType.NEO4J, settings.graph_db_config)

# Check total nodes
result = graph_store.structured_query("MATCH (n) RETURN count(n) as total")
total = result[0]['total'] if result else 0
print(f"Total nodes in Neo4j: {total}")

# Check EEE_F111 nodes
result2 = graph_store.structured_query("MATCH (n:EEE_F111) RETURN count(n) as total")
eee_total = result2[0]['total'] if result2 else 0
print(f"EEE_F111 labeled nodes: {eee_total}")

# Check Overview nodes
result3 = graph_store.structured_query("MATCH (n:EEE_F111:Overview) RETURN count(n) as total")
overview_total = result3[0]['total'] if result3 else 0
print(f"EEE_F111:Overview nodes: {overview_total}")

# Show all labels
result4 = graph_store.structured_query("CALL db.labels()")
print(f"\nAll labels in database:")
for row in result4:
    print(f"  - {row['label']}")

# If there are unlabeled nodes, show some
if total > 0 and eee_total == 0:
    print(f"\n⚠️ Found {total} nodes but none with EEE_F111 label!")
    print("Checking what labels they have...")
    result5 = graph_store.structured_query("MATCH (n) RETURN DISTINCT labels(n) as labels LIMIT 10")
    for row in result5:
        print(f"  Labels: {row['labels']}")
