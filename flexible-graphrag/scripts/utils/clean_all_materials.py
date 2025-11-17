"""
Clean all Materials nodes from Neo4j to start fresh
"""
from neo4j import GraphDatabase

driver = GraphDatabase.driver('bolt://localhost:7687', auth=('neo4j', 'password'))

with driver.session() as session:
    # Count before deletion
    result = session.run('MATCH (n:EEE_F111:Materials) RETURN count(n) as count')
    before_count = result.single()['count']
    print(f"\n📊 Materials nodes before deletion: {before_count}")
    
    if before_count > 0:
        confirm = input(f"\n⚠️  Delete {before_count} Materials nodes? (yes/no): ")
        if confirm.lower() == 'yes':
            # Delete all Materials nodes and their relationships
            session.run('MATCH (n:EEE_F111:Materials) DETACH DELETE n')
            print(f"✅ Deleted {before_count} Materials nodes")
        else:
            print("❌ Deletion cancelled")
    else:
        print("✅ No Materials nodes found")

driver.close()
