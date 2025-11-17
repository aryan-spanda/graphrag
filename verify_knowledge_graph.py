"""
Could be important

Quick Neo4j Verification Script
Run comprehensive checks on the knowledge graph
"""
from neo4j import GraphDatabase

driver = GraphDatabase.driver('bolt://localhost:7687', auth=('neo4j', 'password'))
session = driver.session()

print("="*80)
print("NEO4J KNOWLEDGE GRAPH VERIFICATION")
print("="*80)
print()

# 1. COUNTS
print("📊 NODE COUNTS:")
print("-" * 80)
overview = session.run('MATCH (n:EEE_F111:Overview) RETURN count(n) as c').single()['c']
materials = session.run('MATCH (n:EEE_F111:Materials) RETURN count(n) as c').single()['c']
total = session.run('MATCH (n:EEE_F111) RETURN count(n) as c').single()['c']
print(f"Overview nodes:  {overview:>6}")
print(f"Materials nodes: {materials:>6}")
print(f"Total nodes:     {total:>6}")
print()

# 2. SAMPLE ENTITIES
print("🔍 SAMPLE ENTITIES (first 15):")
print("-" * 80)
result = session.run('''
    MATCH (n:EEE_F111:Materials) 
    RETURN n.name as name, n.parent_topic as topic, n.file_name as file
    LIMIT 15
''')
for i, record in enumerate(result, 1):
    name = record['name']
    topic = record['topic'] or 'N/A'
    file = record['file'] or 'N/A'
    print(f"{i:2}. {name:40} | Topic: {topic[:30]}")
print()

# 3. PDFs PROCESSED
print("📄 PDFs PROCESSED:")
print("-" * 80)
result = session.run('''
    MATCH (n:EEE_F111:Materials)
    WHERE n.file_name IS NOT NULL
    RETURN DISTINCT n.file_name as pdf, count(*) as entities
    ORDER BY entities DESC
''')
for record in result:
    pdf = record['pdf']
    count = record['entities']
    print(f"  {pdf:50} → {count:>4} entities")
print()

# 4. TOPICS WITH MATERIALS
print("📚 TOPICS WITH MATERIALS:")
print("-" * 80)
result = session.run('''
    MATCH (n:EEE_F111:Materials)
    WHERE n.parent_topic IS NOT NULL
    RETURN DISTINCT n.parent_topic as topic, count(*) as entities
    ORDER BY entities DESC
''')
for record in result:
    topic = record['topic']
    count = record['entities']
    print(f"  {topic:50} → {count:>4} entities")
print()

# 5. RELATIONSHIPS
print("🔗 RELATIONSHIPS:")
print("-" * 80)
result = session.run('''
    MATCH (n:EEE_F111:Materials)-[r]->(m:EEE_F111:Materials)
    RETURN type(r) as rel_type, count(*) as count
    ORDER BY count DESC
    LIMIT 15
''')
total_rels = 0
for record in result:
    rel_type = record['rel_type']
    count = record['count']
    total_rels += count
    print(f"  {rel_type:40} → {count:>4} relationships")
print(f"  {'TOTAL':40} → {total_rels:>4} relationships")
print()

# 6. SAMPLE CONCEPT ENTITIES
print("💡 SAMPLE TECHNICAL CONCEPTS:")
print("-" * 80)
result = session.run('''
    MATCH (n:EEE_F111:Materials)
    WHERE n.name =~ '(?i).*(cell|battery|energy|power|vehicle|motor|system).*'
    AND NOT n.name IN ['Source', 'Filesystem', 'Docling', 'File_type', 'File_name', 'File_path', 'Conversion_method']
    RETURN DISTINCT n.name as concept
    LIMIT 20
''')
concepts = [record['concept'] for record in result]
for i, concept in enumerate(concepts, 1):
    print(f"  {i:2}. {concept}")
print()

# 7. OVERVIEW TOPICS
print("📋 OVERVIEW TOPICS:")
print("-" * 80)
result = session.run('''
    MATCH (n:EEE_F111:Overview) 
    RETURN n.name as name, n.description as desc
    ORDER BY n.name
''')
for i, record in enumerate(result, 1):
    name = record['name']
    desc = record['desc'] or 'No description'
    print(f"{i}. {name}")
    if desc and desc != 'No description':
        print(f"   {desc[:100]}...")
print()

print("="*80)
print("✅ VERIFICATION COMPLETE")
print("="*80)
print()
print("To view graph visually:")
print("  1. Open Neo4j Browser: http://localhost:7474")
print("  2. Run: MATCH (n:EEE_F111:Materials)-[r]->(m) RETURN n, r, m LIMIT 50")
print()
print("To test chatbot:")
print("  1. Open: http://localhost:3000")
print("  2. Click EEE_F111 → 'Ask Questions' tab")
print()

session.close()
driver.close()
