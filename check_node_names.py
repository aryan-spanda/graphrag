"""Check what data is in the nodes"""
import sys, os
os.chdir(r'C:\Users\f2019\Documents\flexible-graphrag\flexible-graphrag')
sys.path.insert(0, r'C:\Users\f2019\Documents\flexible-graphrag\flexible-graphrag')
from factories import DatabaseFactory
from config import Settings, GraphDBType

settings = Settings()
graph_store = DatabaseFactory.create_graph_store(GraphDBType.NEO4J, settings.graph_db_config)

# Get sample TOPIC nodes with their properties
result = graph_store.structured_query("""
    MATCH (n:EEE_F111:Overview:TOPIC)
    RETURN n.name as name, n.id as id, labels(n) as labels
    LIMIT 10
""")

print("Sample TOPIC nodes:")
for row in result:
    print(f"  - {row['name']} (labels: {[l for l in row['labels'] if l not in ['__Node__', '__Entity__', 'EEE_F111', 'Overview']]})")

# Get sample CONCEPT nodes
result2 = graph_store.structured_query("""
    MATCH (n:EEE_F111:Overview:CONCEPT)
    RETURN n.name as name, labels(n) as labels
    LIMIT 10
""")

print("\nSample CONCEPT nodes:")
for row in result2:
    print(f"  - {row['name']}")

# Get relationships
result3 = graph_store.structured_query("""
    MATCH (a:EEE_F111:Overview)-[r]->(b:EEE_F111:Overview)
    RETURN type(r) as rel_type, a.name as from_node, b.name as to_node
    LIMIT 10
""")

print("\nSample relationships:")
for row in result3:
    print(f"  {row['from_node']} --[{row['rel_type']}]--> {row['to_node']}")
