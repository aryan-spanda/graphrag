"""
Clear existing Materials nodes to start fresh
Keeps Overview nodes intact
"""
from neo4j import GraphDatabase

driver = GraphDatabase.driver('bolt://localhost:7687', auth=('neo4j', 'password'))
session = driver.session()

print("="*80)
print("CLEARING MATERIALS NODES")
print("="*80)
print()

# Count before
materials_count = session.run('MATCH (n:EEE_F111:Materials) RETURN count(n) as c').single()['c']
overview_count = session.run('MATCH (n:EEE_F111:Overview) RETURN count(n) as c').single()['c']

print(f"Current state:")
print(f"  Overview nodes:  {overview_count} (will be kept)")
print(f"  Materials nodes: {materials_count} (will be deleted)")
print()

if materials_count == 0:
    print("✓ No Materials nodes to delete")
else:
    confirm = input(f"Delete {materials_count} Materials nodes? (yes/no): ")
    
    if confirm.lower() in ['yes', 'y']:
        print()
        print("🗑️  Deleting Materials nodes...")
        session.run('MATCH (n:EEE_F111:Materials) DETACH DELETE n')
        
        # Verify
        remaining = session.run('MATCH (n:EEE_F111:Materials) RETURN count(n) as c').single()['c']
        overview_check = session.run('MATCH (n:EEE_F111:Overview) RETURN count(n) as c').single()['c']
        
        print(f"✅ Deleted {materials_count - remaining} nodes")
        print(f"✓ Overview nodes intact: {overview_check}")
        print()
        print("Ready for fresh knowledge graph creation!")
    else:
        print("Cancelled.")

print()
session.close()
driver.close()
