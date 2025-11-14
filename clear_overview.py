"""
Clear existing Overview graph and reprocess with simple topic-only schema
"""
import sys
import os
os.chdir(r'C:\Users\f2019\Documents\flexible-graphrag\flexible-graphrag')
sys.path.insert(0, r'C:\Users\f2019\Documents\flexible-graphrag\flexible-graphrag')

from factories import DatabaseFactory
from config import Settings, GraphDBType

# Create graph store
settings = Settings()
graph_store = DatabaseFactory.create_graph_store(
    GraphDBType.NEO4J,
    settings.graph_db_config
)

print("Clearing existing EEE_F111:Overview graph...")

# Delete all Overview nodes and relationships
result = graph_store.structured_query("""
    MATCH (n:EEE_F111:Overview)
    DETACH DELETE n
    RETURN count(n) as deleted_count
""")

deleted = result[0]['deleted_count'] if result else 0
print(f"✅ Deleted {deleted} Overview nodes")

# Also clear the Weaviate collection
print("\nClearing Weaviate collection EEE_F111_Overview...")
try:
    import weaviate
    client = weaviate.Client("http://localhost:8081")
    client.schema.delete_class("EEE_F111_Overview")
    print("✅ Cleared Weaviate collection")
except Exception as e:
    print(f"Note: {e}")

print("\n✅ Ready to reprocess with simple topic-only schema!")
