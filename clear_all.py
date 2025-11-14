"""Clear ALL nodes from Neo4j"""
import sys, os
os.chdir(r'C:\Users\f2019\Documents\flexible-graphrag\flexible-graphrag')
sys.path.insert(0, r'C:\Users\f2019\Documents\flexible-graphrag\flexible-graphrag')
from factories import DatabaseFactory
from config import Settings, GraphDBType

settings = Settings()
graph_store = DatabaseFactory.create_graph_store(GraphDBType.NEO4J, settings.graph_db_config)

print("Clearing ALL nodes from Neo4j...")
result = graph_store.structured_query("MATCH (n) DETACH DELETE n RETURN count(n) as deleted")
deleted = result[0]['deleted'] if result else 0
print(f"✅ Deleted {deleted} nodes")
