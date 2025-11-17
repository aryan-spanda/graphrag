"""
Clean all data from Neo4j database - complete fresh start
"""
from neo4j import GraphDatabase

# Connect to Neo4j
driver = GraphDatabase.driver("bolt://localhost:7687", auth=("neo4j", "password"))

def clean_all_data():
    with driver.session(database="neo4j") as session:
        # Delete all nodes and relationships
        print("Deleting all nodes and relationships from Neo4j...")
        result = session.run("""
            MATCH (n)
            DETACH DELETE n
        """)
        
        print("✅ All data deleted!")
        
        # Verify
        result = session.run("MATCH (n) RETURN count(n) as count")
        count = result.single()["count"]
        print(f"Remaining nodes: {count}")
        
        if count == 0:
            print("\n🎉 Neo4j is now completely clean!")
        else:
            print(f"\n⚠️ Warning: {count} nodes still remain")

if __name__ == "__main__":
    clean_all_data()
    driver.close()
