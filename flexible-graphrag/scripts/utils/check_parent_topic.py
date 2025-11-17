"""Check if parent_topic is set on newly created nodes"""
from neo4j import GraphDatabase

driver = GraphDatabase.driver('bolt://localhost:7687', auth=('neo4j', 'password'))

with driver.session() as session:
    # Check thomas_fcev nodes
    result = session.run('''
        MATCH (n:EEE_F111:Materials)
        WHERE n.file_name = "thomas_fcev_vs_battery_evs.pdf"
        RETURN n.parent_topic as parent, n.name as name, labels(n) as labels
        LIMIT 10
    ''')
    
    records = list(result)
    print(f"\n{'='*80}")
    print("NODES FROM Electric hybrid problem.pdf")
    print(f"{'='*80}\n")
    
    for r in records:
        print(f"  Name: {r['name']}")
        print(f"  Parent Topic: {r['parent']}")
        print(f"  Labels: {r['labels']}")
        print()
    
    # Count by parent_topic
    result2 = session.run('''
        MATCH (n:EEE_F111:Materials)
        RETURN n.parent_topic as parent, count(n) as count
        ORDER BY count DESC
    ''')
    
    print(f"\n{'='*80}")
    print("ALL NODES BY PARENT_TOPIC")
    print(f"{'='*80}\n")
    
    for r in result2:
        parent = r['parent'] if r['parent'] else 'None'
        print(f"  {parent}: {r['count']} nodes")

driver.close()
