"""
Check Materials nodes per topic
"""
from neo4j import GraphDatabase

driver = GraphDatabase.driver('bolt://localhost:7687', auth=('neo4j', 'password'))
session = driver.session(database='neo4j')

print("\n" + "="*80)
print("MATERIALS NODES BY TOPIC")
print("="*80 + "\n")

# Get count per topic
query = """
MATCH (n:EEE_F111:Materials:SUBTOPIC)
RETURN n.parent_topic as Topic, count(*) as NodeCount
ORDER BY NodeCount DESC
"""

result = session.run(query)

total = 0
for record in result:
    topic = record['Topic']
    count = record['NodeCount']
    total += count
    print(f"📚 {topic}")
    print(f"   Nodes: {count:,}\n")

print("="*80)
print(f"Total Materials nodes: {total:,}")
print("="*80 + "\n")

# Check which topics are still processing
all_topics = [
    "Introduction to Hybrid and Electric vehicles",
    "Battery energy storage system", 
    "Fuel cell vehicles",
    "Hybrid vehicle topology"
]

print("PROCESSING STATUS:")
print("="*80 + "\n")

for topic in all_topics:
    query = f"""
    MATCH (n:EEE_F111:Materials:SUBTOPIC {{parent_topic: "{topic}"}})
    RETURN count(n) as count
    """
    result = session.run(query)
    count = result.single()['count']
    
    status = "✅ Processed" if count > 0 else "⏳ Processing..."
    print(f"{status} {topic}: {count:,} nodes")

session.close()
driver.close()
